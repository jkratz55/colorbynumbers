// A developer tool for looking at pictures without launching the app.
//
//   picture-tool sheet <folder> <out.png>   Validate every puzzle-*.json in a folder
//                                           and draw them all on one contact sheet.
//   picture-tool photo <image> <out.png>    Convert a photo at each difficulty and
//                                           draw the results side by side.
//   picture-tool convert <image> <out.json> <id> <title> <category> <size> <colors>
//                                           Turn the centre square of an image into a
//                                           bundled picture, `size` cells on each side
//                                           in at most `colors` colors.
//
// Run it through Tools/picture-tool.sh, which compiles it together with the app's
// own model and rendering code so both always agree.

import AppKit
import CoreGraphics
import Foundation
import ImageIO
import UniformTypeIdentifiers

struct Tile {
    var image: CGImage
    var caption: String
}

func fail(_ message: String) -> Never {
    FileHandle.standardError.write(Data((message + "\n").utf8))
    exit(1)
}

func writePNG(_ image: CGImage, to path: String) {
    let url = URL(fileURLWithPath: path)
    guard let destination = CGImageDestinationCreateWithURL(url as CFURL, UTType.png.identifier as CFString, 1, nil) else {
        fail("Cannot write \(path)")
    }
    CGImageDestinationAddImage(destination, image, nil)
    guard CGImageDestinationFinalize(destination) else { fail("Cannot write \(path)") }
}

/// Lays tiles out in a grid, each on a white card with a caption underneath.
func contactSheet(_ tiles: [Tile], columns: Int, tileSize: Int) -> CGImage {
    let gap = 24
    let captionHeight = 30
    let rows = Int((Double(tiles.count) / Double(columns)).rounded(.up))
    let width = columns * (tileSize + gap) + gap
    let height = rows * (tileSize + captionHeight + gap) + gap

    guard let context = CGContext(
        data: nil,
        width: width,
        height: height,
        bitsPerComponent: 8,
        bytesPerRow: 0,
        space: CGColorSpace(name: CGColorSpace.sRGB)!,
        bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue
    ) else { fail("Cannot create a drawing context") }

    context.setFillColor(CGColor(red: 0.86, green: 0.88, blue: 0.93, alpha: 1))
    context.fill(CGRect(x: 0, y: 0, width: width, height: height))
    context.interpolationQuality = .none

    NSGraphicsContext.current = NSGraphicsContext(cgContext: context, flipped: false)
    let attributes: [NSAttributedString.Key: Any] = [
        .font: NSFont.systemFont(ofSize: 15, weight: .semibold),
        .foregroundColor: NSColor(white: 0.15, alpha: 1),
    ]

    for (index, tile) in tiles.enumerated() {
        let column = index % columns
        let row = index / columns
        let x = gap + column * (tileSize + gap)
        // Core Graphics counts up from the bottom; rows are laid out from the top.
        let top = height - gap - row * (tileSize + captionHeight + gap)
        let card = CGRect(x: x, y: top - tileSize, width: tileSize, height: tileSize)

        context.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1))
        context.fill(card)

        let inset = card.insetBy(dx: 10, dy: 10)
        let scale = min(inset.width / CGFloat(tile.image.width), inset.height / CGFloat(tile.image.height))
        let size = CGSize(width: CGFloat(tile.image.width) * scale, height: CGFloat(tile.image.height) * scale)
        context.interpolationQuality = scale >= 1 ? .none : .high
        context.draw(tile.image, in: CGRect(
            x: inset.midX - size.width / 2,
            y: inset.midY - size.height / 2,
            width: size.width,
            height: size.height
        ))

        (tile.caption as NSString).draw(
            at: CGPoint(x: CGFloat(x), y: card.minY - CGFloat(captionHeight) + 6),
            withAttributes: attributes
        )
    }

    guard let image = context.makeImage() else { fail("Cannot finish the sheet") }
    return image
}

func makeSheet(folder: String, output: String) {
    let folderURL = URL(fileURLWithPath: folder)
    let files = ((try? FileManager.default.contentsOfDirectory(at: folderURL, includingPropertiesForKeys: nil)) ?? [])
        .filter { $0.lastPathComponent.hasPrefix("puzzle-") && $0.pathExtension == "json" }
        .sorted { $0.lastPathComponent < $1.lastPathComponent }
    guard !files.isEmpty else { fail("No puzzle-*.json files in \(folder)") }

    var puzzles: [Puzzle] = []
    var problems = 0
    for file in files {
        do {
            puzzles.append(try PuzzleFile.decode(Data(contentsOf: file)).makePuzzle())
        } catch {
            problems += 1
            print("✗ \(file.lastPathComponent): \(error)")
        }
    }

    puzzles.sort { ($0.category, $0.cells.count, $0.title) < ($1.category, $1.cells.count, $1.title) }
    let tiles = puzzles.compactMap { puzzle -> Tile? in
        guard let image = PuzzleRenderer.image(for: puzzle, filled: nil) else { return nil }
        return Tile(
            image: image,
            caption: "\(puzzle.title) · \(puzzle.category) · \(puzzle.width)×\(puzzle.height) · \(puzzle.palette.count)c"
        )
    }
    writePNG(contactSheet(tiles, columns: 5, tileSize: 300), to: output)

    for puzzle in puzzles {
        let smallest = puzzle.counts.dropFirst().min() ?? 0
        print("✓ \(puzzle.id): \(puzzle.width)×\(puzzle.height), \(puzzle.palette.count) colors, \(puzzle.paintableCount) cells, rarest color \(smallest) cells")
    }
    print("\(puzzles.count) pictures, \(problems) problems → \(output)")
    if problems > 0 { exit(1) }
}

func convertPhoto(path: String, output: String) {
    guard let data = FileManager.default.contents(atPath: path) else { fail("Cannot read \(path)") }
    var tiles: [Tile] = []

    do {
        let side = 512
        let original = try ImageQuantizer.decodeCentreSquare(data, side: side)
        if let image = PuzzleRenderer.makeImage(width: side, height: side, pixels: original) {
            tiles.append(Tile(image: image, caption: "Original"))
        }

        let levels: [(String, ImageQuantizer.Options)] = [
            ("Easy", .easy), ("Medium", .medium), ("Hard", .hard), ("Super", .expert),
        ]
        for (name, options) in levels {
            let samples = options.gridSize * ImageQuantizer.supersampling
            let started = Date()
            let result = ImageQuantizer.quantize(
                rgba: try ImageQuantizer.decodeCentreSquare(data, side: samples),
                side: samples,
                options: options
            )
            let seconds = Date().timeIntervalSince(started)
            let puzzle = Puzzle(
                id: name, title: name, category: "photo",
                width: result.width, height: result.height,
                palette: result.palette, cells: result.cells
            )
            if let image = PuzzleRenderer.image(for: puzzle, filled: nil) {
                tiles.append(Tile(
                    image: image,
                    caption: "\(name) · \(result.width)×\(result.height) · \(result.palette.count)c · \(String(format: "%.2f", seconds))s"
                ))
            }
        }
    } catch {
        fail("Cannot convert \(path): \(error)")
    }

    writePNG(contactSheet(tiles, columns: tiles.count, tileSize: 360), to: output)
    print("→ \(output)")
}

/// Writes a picture file for the app's Puzzles folder from an image. The result is
/// the same conversion the app's own photo importer makes, at any size.
func convertToPictureFile(
    path: String,
    output: String,
    id: String,
    title: String,
    category: String,
    gridSize: Int,
    colorCount: Int
) {
    // One character per color, as the picture file format requires.
    let symbols = Array("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
    guard gridSize > 0, gridSize * gridSize <= Puzzle.maxCellCount else { fail("Size \(gridSize) is out of range") }
    guard (2...symbols.count).contains(colorCount) else { fail("Colors must be between 2 and \(symbols.count)") }
    guard let data = FileManager.default.contents(atPath: path) else { fail("Cannot read \(path)") }

    let samples = gridSize * ImageQuantizer.supersampling
    let result: ImageQuantizer.Result
    do {
        result = ImageQuantizer.quantize(
            rgba: try ImageQuantizer.decodeCentreSquare(data, side: samples),
            side: samples,
            options: ImageQuantizer.Options(gridSize: gridSize, colorCount: colorCount)
        )
    } catch {
        fail("Cannot convert \(path): \(error)")
    }

    let rows = (0..<result.height).map { row in
        String(result.cells[(row * result.width)..<((row + 1) * result.width)].map { symbols[Int($0) - 1] })
    }
    var palette: [String: String] = [:]
    for (index, color) in result.palette.enumerated() {
        palette[String(symbols[index])] = color.hex
    }
    let file = PuzzleFile(id: id, title: title, category: category, palette: palette, rows: rows, mirror: nil)
    let puzzle: Puzzle
    do {
        puzzle = try file.makePuzzle()
    } catch {
        fail("The converted picture is not valid: \(error)")
    }

    // Laid out like the files Tools/make-pictures.py writes, so they read alike.
    func quoted(_ string: String) -> String {
        let encoded = try? JSONSerialization.data(withJSONObject: string, options: .fragmentsAllowed)
        return encoded.flatMap { String(data: $0, encoding: .utf8) } ?? "\"\""
    }
    var text = "{\n"
    text += "  \"id\": \(quoted(id)),\n"
    text += "  \"title\": \(quoted(title)),\n"
    text += "  \"category\": \(quoted(category)),\n"
    text += "  \"palette\": {\n"
    text += palette.keys.sorted().map { "    \(quoted($0)): \(quoted(palette[$0]!))" }.joined(separator: ",\n")
    text += "\n  },\n"
    text += "  \"rows\": [\n"
    text += rows.map { "    \(quoted($0))" }.joined(separator: ",\n")
    text += "\n  ]\n}\n"

    do {
        try text.write(toFile: output, atomically: true, encoding: .utf8)
    } catch {
        fail("Cannot write \(output): \(error)")
    }
    let smallest = puzzle.counts.dropFirst().min() ?? 0
    print("✓ \(puzzle.id): \(puzzle.width)×\(puzzle.height), \(puzzle.palette.count) colors, rarest color \(smallest) cells → \(output)")
}

let usage = """
    usage: picture-tool sheet <folder> <out.png>
           picture-tool photo <image> <out.png>
           picture-tool convert <image> <out.json> <id> <title> <category> <size> <colors>
    """
let arguments = CommandLine.arguments
guard arguments.count >= 2 else { fail(usage) }
switch (arguments[1], arguments.count) {
case ("sheet", 4):
    makeSheet(folder: arguments[2], output: arguments[3])
case ("photo", 4):
    convertPhoto(path: arguments[2], output: arguments[3])
case ("convert", 9):
    guard let gridSize = Int(arguments[7]), let colorCount = Int(arguments[8]) else { fail(usage) }
    convertToPictureFile(
        path: arguments[2],
        output: arguments[3],
        id: arguments[4],
        title: arguments[5],
        category: arguments[6],
        gridSize: gridSize,
        colorCount: colorCount
    )
default:
    fail(usage)
}
