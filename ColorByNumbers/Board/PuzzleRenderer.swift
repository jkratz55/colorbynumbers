import CoreGraphics
import Foundation

/// Builds the tiny one-pixel-per-cell bitmaps the game is drawn from. Scaled up
/// without smoothing, they become the board, the gallery thumbnails and exports.
nonisolated enum PuzzleRenderer {
    /// The color of cells that carry the selected number and are still empty.
    static let highlight = RGBColor(r: 122, g: 134, b: 158)

    /// Shade of an unfilled cell: a faint grey echo of the finished picture.
    static func paperShade(for color: RGBColor) -> UInt8 {
        UInt8((0.80 + 0.14 * color.luminance) * 255)
    }

    /// RGBA pixels (premultiplied, one per cell) for a picture in progress.
    ///
    /// - Parameters:
    ///   - filled: Which cells show their color. `nil` shows the finished picture.
    ///   - selectedNumber: Unfilled cells with this number are highlighted.
    static func pixels(for puzzle: Puzzle, filled: [Bool]?, selectedNumber: Int? = nil) -> [UInt8] {
        var pixels = [UInt8](repeating: 0, count: puzzle.cells.count * 4)
        for cell in puzzle.cells.indices {
            write(cell: cell, of: puzzle, isFilled: filled?[cell] ?? true, selectedNumber: selectedNumber, into: &pixels)
        }
        return pixels
    }

    /// Updates the pixel of a single cell in place.
    static func write(
        cell: Int,
        of puzzle: Puzzle,
        isFilled: Bool,
        selectedNumber: Int?,
        into pixels: inout [UInt8]
    ) {
        let number = Int(puzzle.cells[cell])
        let offset = cell * 4
        guard number != 0 else {
            pixels[offset] = 0
            pixels[offset + 1] = 0
            pixels[offset + 2] = 0
            pixels[offset + 3] = 0
            return
        }

        let color: RGBColor
        if isFilled {
            color = puzzle.palette[number - 1]
        } else if number == selectedNumber {
            color = highlight
        } else {
            let shade = paperShade(for: puzzle.palette[number - 1])
            color = RGBColor(r: shade, g: shade, b: shade)
        }
        pixels[offset] = color.r
        pixels[offset + 1] = color.g
        pixels[offset + 2] = color.b
        pixels[offset + 3] = 255
    }

    static func makeImage(width: Int, height: Int, pixels: [UInt8]) -> CGImage? {
        guard width > 0, height > 0, pixels.count == width * height * 4,
              let provider = CGDataProvider(data: Data(pixels) as CFData),
              let colorSpace = CGColorSpace(name: CGColorSpace.sRGB)
        else { return nil }

        return CGImage(
            width: width,
            height: height,
            bitsPerComponent: 8,
            bitsPerPixel: 32,
            bytesPerRow: width * 4,
            space: colorSpace,
            bitmapInfo: CGBitmapInfo(rawValue: CGImageAlphaInfo.premultipliedLast.rawValue),
            provider: provider,
            decode: nil,
            shouldInterpolate: false,
            intent: .defaultIntent
        )
    }

    /// One pixel per cell. Empty cells are transparent.
    static func image(for puzzle: Puzzle, filled: [Bool]?, selectedNumber: Int? = nil) -> CGImage? {
        makeImage(
            width: puzzle.width,
            height: puzzle.height,
            pixels: pixels(for: puzzle, filled: filled, selectedNumber: selectedNumber)
        )
    }

    /// The finished picture on a white background, enlarged with crisp edges so it
    /// looks right when saved or shared.
    static func exportImage(for puzzle: Puzzle, longestSide: Int = 1600) -> CGImage? {
        guard let small = image(for: puzzle, filled: nil),
              let colorSpace = CGColorSpace(name: CGColorSpace.sRGB)
        else { return nil }

        let cell = max(1, longestSide / max(puzzle.width, puzzle.height))
        let border = cell
        let width = puzzle.width * cell + border * 2
        let height = puzzle.height * cell + border * 2

        guard let context = CGContext(
            data: nil,
            width: width,
            height: height,
            bitsPerComponent: 8,
            bytesPerRow: 0,
            space: colorSpace,
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue
        ) else { return nil }

        context.setFillColor(red: 1, green: 1, blue: 1, alpha: 1)
        context.fill(CGRect(x: 0, y: 0, width: width, height: height))
        context.interpolationQuality = .none
        context.draw(small, in: CGRect(x: border, y: border, width: puzzle.width * cell, height: puzzle.height * cell))
        return context.makeImage()
    }
}
