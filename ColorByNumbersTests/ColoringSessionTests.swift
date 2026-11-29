import CoreGraphics
import Foundation
import ImageIO
import Testing
@testable import ColorByNumbers

@MainActor
struct ColoringSessionTests {
    /// ```
    /// 1 1 2
    /// 2 . 1
    /// ```
    private let puzzle = Puzzle(
        id: "t", title: "T", category: "fun", width: 3, height: 2,
        palette: [.black, .white],
        cells: [1, 1, 2, 2, 0, 1]
    )

    @Test func startsOnTheFirstColorWithNothingFilled() {
        let session = ColoringSession(puzzle: puzzle)

        #expect(session.selectedNumber == 1)
        #expect(session.remaining == [0, 3, 2])
        #expect(session.filledCount == 0)
        #expect(session.progress == 0)
        #expect(!session.isComplete)
    }

    @Test func onlyCellsOfTheSelectedColorFill() {
        let session = ColoringSession(puzzle: puzzle)

        let result = session.fill([0, 1, 2, 3, 4, 5])

        #expect(result.cells == [0, 1, 5])
        #expect(result.finishedNumber == 1)
        #expect(!result.finishedPuzzle)
        #expect(session.remaining == [0, 0, 2])
        #expect(session.filled == [true, true, false, false, false, true])
    }

    @Test func aCellFillsOnlyOnce() {
        let session = ColoringSession(puzzle: puzzle)
        session.fill([0])

        #expect(session.fill([0]).cells.isEmpty)
        #expect(session.filledCount == 1)
        #expect(session.fillOrder == [0])
    }

    @Test func cellsOffTheBoardAreIgnored() {
        let session = ColoringSession(puzzle: puzzle)

        #expect(session.fill([-1, 6, 99]).cells.isEmpty)
    }

    @Test func fillingTheLastCellCompletesThePicture() {
        let session = ColoringSession(puzzle: puzzle)
        session.fill([0, 1, 5])
        session.select(2)

        #expect(session.fill([2]) == .init(cells: [2], finishedNumber: nil, finishedPuzzle: false))
        #expect(session.fill([3]) == .init(cells: [3], finishedNumber: 2, finishedPuzzle: true))
        #expect(session.isComplete)
        #expect(session.progress == 1)
        #expect(session.fillOrder == [0, 1, 5, 2, 3])
    }

    @Test func selectingAColorOutsideThePaletteDoesNothing() {
        let session = ColoringSession(puzzle: puzzle)
        session.select(0)
        session.select(3)

        #expect(session.selectedNumber == 1)
    }

    @Test func nextUnfinishedColorWrapsAround() {
        let session = ColoringSession(puzzle: puzzle)
        #expect(session.nextUnfinishedNumber(after: 1) == 2)
        #expect(session.nextUnfinishedNumber(after: 2) == 1)

        session.fill([0, 1, 5])
        #expect(session.nextUnfinishedNumber(after: 1) == 2)
        #expect(session.nextUnfinishedNumber(after: 2) == 2)

        session.select(2)
        session.fill([2, 3])
        #expect(session.nextUnfinishedNumber(after: 2) == nil)
    }

    @Test func restoresSavedProgressAndSkipsNonsense() {
        // A repeat, an empty cell and an index off the board are all dropped.
        let session = ColoringSession(puzzle: puzzle, fillOrder: [0, 0, 4, 99, 5])

        #expect(session.fillOrder == [0, 5])
        #expect(session.filled == [true, false, false, false, false, true])
        #expect(session.remaining == [0, 1, 2])
        #expect(session.selectedNumber == 1)
    }

    @Test func restoredSessionSelectsTheFirstUnfinishedColor() {
        let session = ColoringSession(puzzle: puzzle, fillOrder: [0, 1, 5])

        #expect(session.selectedNumber == 2)
    }

    @Test func hintPointsAtTheNearestWaitingCell() {
        let session = ColoringSession(puzzle: puzzle)

        #expect(session.hintCell(nearColumn: 2, row: 1) == 5)
        #expect(session.hintCell(nearColumn: 0, row: 0) == 0)

        session.fill([0, 1, 5])
        #expect(session.hintCell(nearColumn: 0, row: 0) == nil)
    }

    @Test func fillOrderSurvivesEncoding() {
        let order: [UInt16] = [0, 1, 255, 256, 4095, 65535]

        let data = FillOrderCodec.encode(order)

        #expect(data.count == order.count * 2)
        #expect(FillOrderCodec.decode(data) == order)
        #expect(FillOrderCodec.decode(Data()) == [])
    }

    @Test func filledMaskFollowsTheOrder() {
        #expect(FillOrderCodec.filledMask(for: puzzle, order: [5, 0, 4, 99]) == [true, false, false, false, false, true])
        #expect(FillOrderCodec.filledMask(for: puzzle, order: [5, 0], count: 1) == [false, false, false, false, false, true])
    }
}

@MainActor
struct StrokeRasterizerTests {
    @Test func aTinyBrushStillHitsTheCellUnderIt() {
        let cells = StrokeRasterizer.cells(at: CGPoint(x: 2.5, y: 1.5), radius: 0.01, columns: 5, rows: 5)

        #expect(cells == [7])
    }

    @Test func aBrushCoversEveryCellItOverlaps() {
        // Radius 1 from the middle of a cell reaches the eight cells around it.
        let cells = StrokeRasterizer.cells(at: CGPoint(x: 2.5, y: 2.5), radius: 1, columns: 5, rows: 5)

        #expect(Set(cells) == [6, 7, 8, 11, 12, 13, 16, 17, 18])
    }

    @Test func theBoardEdgeClipsTheBrush() {
        let cells = StrokeRasterizer.cells(at: CGPoint(x: 0.2, y: 0.2), radius: 1, columns: 5, rows: 5)

        // The diagonal neighbour is just out of reach.
        #expect(Set(cells) == [0, 1, 5])
        #expect(StrokeRasterizer.cells(at: CGPoint(x: -5, y: -5), radius: 1, columns: 5, rows: 5).isEmpty)
    }

    @Test func aFastStrokeLeavesNoGaps() {
        let start = CGPoint(x: 0.5, y: 0.5)
        let end = CGPoint(x: 29.5, y: 17.5)

        let cells = Set(StrokeRasterizer.cells(from: start, to: end, radius: 0.05, columns: 30, rows: 20))

        // Every cell the finger passed over must be in the stroke.
        for step in 0...2000 {
            let t = CGFloat(step) / 2000
            let column = Int(start.x + (end.x - start.x) * t)
            let row = Int(start.y + (end.y - start.y) * t)
            #expect(cells.contains(row * 30 + column), "missed (\(column), \(row))")
        }
    }

    @Test func eachCellIsReportedOnce() {
        let cells = StrokeRasterizer.cells(
            from: CGPoint(x: 1, y: 1), to: CGPoint(x: 8, y: 1), radius: 1.5, columns: 10, rows: 10
        )

        #expect(cells.count == Set(cells).count)
    }
}

@MainActor
struct PuzzleRendererTests {
    private let red = RGBColor(r: 200, g: 10, b: 20)
    private let blue = RGBColor(r: 10, g: 20, b: 200)

    private var puzzle: Puzzle {
        Puzzle(id: "t", title: "T", category: "fun", width: 3, height: 1, palette: [red, blue], cells: [1, 0, 2])
    }

    @Test func finishedPictureShowsEveryColor() {
        let pixels = PuzzleRenderer.pixels(for: puzzle, filled: nil)

        #expect(Array(pixels[0..<4]) == [200, 10, 20, 255])
        #expect(Array(pixels[4..<8]) == [0, 0, 0, 0], "empty cells are transparent")
        #expect(Array(pixels[8..<12]) == [10, 20, 200, 255])
    }

    @Test func unfilledCellsAreGreyAndTheSelectedNumberIsHighlighted() {
        let pixels = PuzzleRenderer.pixels(for: puzzle, filled: [false, false, false], selectedNumber: 2)

        let shade = PuzzleRenderer.paperShade(for: red)
        #expect(Array(pixels[0..<4]) == [shade, shade, shade, 255])
        let highlight = PuzzleRenderer.highlight
        #expect(Array(pixels[8..<12]) == [highlight.r, highlight.g, highlight.b, 255])
    }

    @Test func savedPicturesArePNGsOfTheSameSize() throws {
        let export = try #require(PuzzleRenderer.exportImage(for: puzzle, longestSide: 300))

        let data = try #require(PhotoSaver.pngData(for: export))

        #expect(Array(data.prefix(4)) == [0x89, 0x50, 0x4E, 0x47], "PNG signature")
        let source = try #require(CGImageSourceCreateWithData(data as CFData, nil))
        let decoded = try #require(CGImageSourceCreateImageAtIndex(source, 0, nil))
        #expect(decoded.width == export.width)
        #expect(decoded.height == export.height)
    }

    @Test func imagesAreOnePixelPerCell() throws {
        let image = try #require(PuzzleRenderer.image(for: puzzle, filled: nil))
        #expect(image.width == 3)
        #expect(image.height == 1)

        let export = try #require(PuzzleRenderer.exportImage(for: puzzle, longestSide: 300))
        #expect(export.width == 500, "three 100-pixel cells plus a one-cell border each side")
        #expect(export.height == 300)
    }
}
