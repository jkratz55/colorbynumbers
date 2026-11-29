import CoreGraphics
import Foundation
import ImageIO
import Testing
@testable import ColorByNumbers

@MainActor
struct ImageQuantizerTests {
    private let red = RGBColor(r: 220, g: 40, b: 40)
    private let green = RGBColor(r: 40, g: 170, b: 70)
    private let blue = RGBColor(r: 40, g: 80, b: 220)
    private let yellow = RGBColor(r: 250, g: 220, b: 50)

    /// RGBA samples for a `side × side` image painted by `color`.
    private func samples(side: Int, color: (_ x: Int, _ y: Int) -> RGBColor) -> [UInt8] {
        var rgba: [UInt8] = []
        rgba.reserveCapacity(side * side * 4)
        for y in 0..<side {
            for x in 0..<side {
                let pixel = color(x, y)
                rgba += [pixel.r, pixel.g, pixel.b, 255]
            }
        }
        return rgba
    }

    /// Four flat quadrants.
    private func quadrants(side: Int) -> [UInt8] {
        samples(side: side) { x, y in
            switch (x < side / 2, y < side / 2) {
            case (true, true): red
            case (false, true): green
            case (true, false): blue
            case (false, false): yellow
            }
        }
    }

    private func closeTo(_ a: RGBColor, _ b: RGBColor, within tolerance: Int = 45) -> Bool {
        abs(Int(a.r) - Int(b.r)) <= tolerance
            && abs(Int(a.g) - Int(b.g)) <= tolerance
            && abs(Int(a.b) - Int(b.b)) <= tolerance
    }

    @Test func findsTheColorsOfAFlatImage() {
        let grid = 12
        let side = grid * ImageQuantizer.supersampling
        let result = ImageQuantizer.quantize(rgba: quadrants(side: side), side: side, options: .init(gridSize: grid, colorCount: 8))

        #expect(result.width == grid)
        #expect(result.height == grid)
        #expect(result.palette.count == 4, "similar groups are merged, so four colors stay four")
        for expected in [red, green, blue, yellow] {
            #expect(result.palette.contains { closeTo($0, expected) }, "missing \(expected.hex)")
        }

        // Each quadrant is one number throughout.
        let corners = [0, grid - 1, grid * (grid - 1), grid * grid - 1].map { result.cells[$0] }
        #expect(Set(corners).count == 4)
        for row in 0..<grid {
            for column in 0..<grid {
                let corner = corners[(row < grid / 2 ? 0 : 2) + (column < grid / 2 ? 0 : 1)]
                #expect(result.cells[row * grid + column] == corner)
            }
        }
    }

    @Test func everyCellGetsAValidNumber() {
        let grid = 20
        let side = grid * ImageQuantizer.supersampling
        // A smooth two-way gradient: many more colors than the palette allows.
        let rgba = samples(side: side) { x, y in
            RGBColor(r: UInt8(x * 255 / side), g: UInt8(y * 255 / side), b: 128)
        }

        let result = ImageQuantizer.quantize(rgba: rgba, side: side, options: .init(gridSize: grid, colorCount: 6))

        #expect(result.cells.count == grid * grid)
        #expect(result.palette.count >= 2)
        #expect(result.palette.count <= 6)
        #expect(result.cells.allSatisfy { $0 >= 1 && Int($0) <= result.palette.count })
        #expect(Set(result.palette).count == result.palette.count, "no duplicate colors")
        #expect(Set(result.cells).count == result.palette.count, "every color is used")
    }

    @Test func numbersColorsFromMostUsedToLeast() {
        let grid = 20
        let side = grid * ImageQuantizer.supersampling
        // Three quarters red, one quarter blue.
        let rgba = samples(side: side) { x, _ in x < side * 3 / 4 ? red : blue }

        let result = ImageQuantizer.quantize(rgba: rgba, side: side, options: .init(gridSize: grid, colorCount: 4))

        #expect(result.palette.count == 2)
        #expect(closeTo(result.palette[0], red))
        #expect(closeTo(result.palette[1], blue))
    }

    @Test func absorbsStraySpecks() {
        let grid = 16
        let side = grid * ImageQuantizer.supersampling
        let slightlyDifferent = RGBColor(r: 200, g: 70, b: 60)
        // A red field with one cell that is only a little off, next to a blue half.
        let rgba = samples(side: side) { x, y in
            if x >= side / 2 { return blue }
            let inSpeck = (8..<12).contains(x) && (8..<12).contains(y)
            return inSpeck ? slightlyDifferent : red
        }

        let result = ImageQuantizer.quantize(rgba: rgba, side: side, options: .init(gridSize: grid, colorCount: 6))

        #expect(result.palette.count == 2)
        #expect(result.cells[2 * grid + 2] == result.cells[0], "the speck took on its surroundings")
    }

    @Test func givesTheSameAnswerEveryTime() {
        let grid = 16
        let side = grid * ImageQuantizer.supersampling
        let rgba = samples(side: side) { x, y in
            RGBColor(r: UInt8((x * 7 + y * 3) % 256), g: UInt8((x * 2 + y * 11) % 256), b: UInt8((x + y) % 256))
        }
        let options = ImageQuantizer.Options(gridSize: grid, colorCount: 8)

        #expect(ImageQuantizer.quantize(rgba: rgba, side: side, options: options)
            == ImageQuantizer.quantize(rgba: rgba, side: side, options: options))
    }

    @Test func rejectsDataThatIsNotAnImage() async {
        await #expect(throws: ImageQuantizer.Failure.self) {
            try await ImageQuantizer.makePicture(from: Data("not a picture".utf8), options: .easy)
        }
    }

    @Test func convertsARealImageFile() async throws {
        // Render a small PNG, then run it through the same path a photo takes.
        let source = Puzzle(
            id: "t", title: "T", category: "fun", width: 2, height: 2,
            palette: [red, green, blue, yellow], cells: [1, 2, 3, 4]
        )
        let image = try #require(PuzzleRenderer.exportImage(for: source, longestSide: 400))
        let data = NSMutableData()
        let destination = try #require(CGImageDestinationCreateWithData(data, "public.png" as CFString, 1, nil))
        CGImageDestinationAddImage(destination, image, nil)
        #expect(CGImageDestinationFinalize(destination))

        let result = try await ImageQuantizer.makePicture(from: data as Data, options: .easy)

        #expect(result.width == 20)
        #expect(result.cells.count == 400)
        // Four colors plus the white border around the export.
        #expect(result.palette.count == 5)
    }

    @Test func okLabRoundTripsColors() {
        for color in [RGBColor.black, .white, red, green, blue, yellow, RGBColor(r: 128, g: 128, b: 128)] {
            let back = OKLab(color).rgb
            #expect(closeTo(back, color, within: 1), "\(color.hex) became \(back.hex)")
        }
    }
}
