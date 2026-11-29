import CoreGraphics
import Foundation
import Testing
@testable import ColorByNumbers

@MainActor
struct PuzzleFileTests {
    private func file(
        rows: [String],
        palette: [String: String] = ["a": "#FF0000", "b": "#00FF00"],
        mirror: Bool? = nil
    ) -> PuzzleFile {
        PuzzleFile(id: "test", title: "Test", category: "fun", palette: palette, rows: rows, mirror: mirror)
    }

    @Test func numbersColorsInOrderOfFirstAppearance() throws {
        let puzzle = try file(rows: ["b.a", "aab"]).makePuzzle()

        #expect(puzzle.id == "builtin.test")
        #expect(puzzle.width == 3)
        #expect(puzzle.height == 2)
        #expect(puzzle.cells == [1, 0, 2, 2, 2, 1])
        #expect(puzzle.palette == [RGBColor(r: 0, g: 255, b: 0), RGBColor(r: 255, g: 0, b: 0)])
        #expect(puzzle.counts == [1, 2, 3])
        #expect(puzzle.paintableCount == 5)
    }

    @Test func mirrorReflectsEveryRow() throws {
        let puzzle = try file(rows: ["a.", "ab"], mirror: true).makePuzzle()

        #expect(puzzle.width == 4)
        #expect(puzzle.cells == [1, 0, 0, 1, 1, 2, 2, 1])
    }

    @Test func decodesFromJSON() throws {
        let json = """
        { "id": "dot", "title": "Dot", "category": "fun", "palette": { "x": "#102030" }, "rows": ["x"] }
        """
        let puzzle = try PuzzleFile.decode(Data(json.utf8)).makePuzzle()

        #expect(puzzle.title == "Dot")
        #expect(puzzle.palette == [RGBColor(r: 0x10, g: 0x20, b: 0x30)])
    }

    @Test func rejectsRowsOfDifferentLengths() {
        #expect(throws: PuzzleFile.ValidationError.raggedRow(row: 1, expected: 3, found: 2)) {
            try file(rows: ["aab", "ab"]).makePuzzle()
        }
    }

    @Test func rejectsSymbolsThatAreNotInThePalette() {
        #expect(throws: PuzzleFile.ValidationError.unknownSymbol("z", row: 0)) {
            try file(rows: ["abz"]).makePuzzle()
        }
    }

    @Test func rejectsColorsThatAreNeverUsed() {
        #expect(throws: PuzzleFile.ValidationError.unusedColor(key: "b")) {
            try file(rows: ["aa"]).makePuzzle()
        }
    }

    @Test func rejectsMalformedColors() {
        #expect(throws: PuzzleFile.ValidationError.badColor(key: "a", value: "red")) {
            try file(rows: ["a"], palette: ["a": "red"]).makePuzzle()
        }
    }

    @Test func rejectsEmptyPictures() {
        #expect(throws: PuzzleFile.ValidationError.noRows) {
            try file(rows: []).makePuzzle()
        }
        #expect(throws: PuzzleFile.ValidationError.nothingToPaint) {
            try file(rows: ["..."], palette: [:]).makePuzzle()
        }
    }

    @Test func parsesHexColors() {
        #expect(RGBColor(hex: "#1E88E5") == RGBColor(r: 0x1E, g: 0x88, b: 0xE5))
        #expect(RGBColor(hex: "ffffff") == .white)
        #expect(RGBColor(hex: "#FFF") == nil)
        #expect(RGBColor(hex: "#GG0000") == nil)
        #expect(RGBColor(hex: "+12345") == nil)
        #expect(RGBColor(r: 0x1E, g: 0x88, b: 0xE5).hex == "#1E88E5")
    }
}

/// Checks the pictures that actually ship in the app bundle.
@MainActor
struct BundledPicturesTests {
    private let library = PuzzleLibrary()

    @Test func everyBundledPictureLoads() {
        #expect(library.problems.isEmpty, "\(library.problems)")
        #expect(library.puzzles.count >= 30)
    }

    @Test func everyPictureBelongsToAShelf() {
        let shelves = Set(PuzzleLibrary.categories.map(\.id))
        for puzzle in library.puzzles {
            #expect(shelves.contains(puzzle.category), "\(puzzle.id) is in unknown category \(puzzle.category)")
        }
    }

    @Test func everyShelfHasPictures() {
        for category in PuzzleLibrary.categories {
            #expect(!library.puzzles(in: category).isEmpty, "\(category.title) is empty")
        }
    }

    /// Older children need something that lasts longer than the small pictures.
    @Test func everyShelfHasBiggerPictures() {
        for category in PuzzleLibrary.categories {
            let difficulties = Set(library.puzzles(in: category).map(\.difficulty))
            #expect(difficulties.contains(.medium), "\(category.title) has no medium picture")
            #expect(difficulties.contains(.hard), "\(category.title) has no hard picture")
        }
    }

    @Test func picturesAreASensibleSizeForChildren() {
        for puzzle in library.puzzles {
            #expect(puzzle.paintableCount >= 50, "\(puzzle.id) has too little to color")
            #expect(max(puzzle.width, puzzle.height) <= 64, "\(puzzle.id) is too large")
            #expect(puzzle.palette.count <= 32, "\(puzzle.id) has too many colors")
        }
    }

    @Test func picturesCanBeLookedUpByID() throws {
        let first = try #require(library.puzzles.first)
        #expect(library.puzzle(withID: first.id) == first)
        #expect(library.puzzle(withID: "builtin.no-such-picture") == nil)
    }
}
