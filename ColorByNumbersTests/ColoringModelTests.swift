import CoreGraphics
import Foundation
import SwiftData
import Testing
@testable import ColorByNumbers

/// Saving and restoring progress, against a throwaway in-memory store.
@MainActor
struct ColoringModelTests {
    private let container = AppStore.makeContainer(inMemory: true)
    private let sounds: SoundPlayer

    /// ```
    /// 1 1 2
    /// 2 . 1
    /// ```
    private let puzzle = Puzzle(
        id: "test.picture", title: "T", category: "fun", width: 3, height: 2,
        palette: [.black, .white],
        cells: [1, 1, 2, 2, 0, 1]
    )

    init() throws {
        // A private settings store, so tests never change the real app's sound setting.
        let defaults = try #require(UserDefaults(suiteName: "tests.\(UUID().uuidString)"))
        sounds = SoundPlayer(defaults: defaults)
        sounds.isEnabled = false
    }

    private var context: ModelContext { container.mainContext }

    private func makeModel() -> ColoringModel {
        ColoringModel(puzzle: puzzle, context: context, sounds: sounds)
    }

    private func paint(_ cells: [Int], in model: ColoringModel) {
        model.handleFill(model.session.fill(cells))
    }

    private func savedRecords() throws -> [PuzzleProgress] {
        try context.fetch(FetchDescriptor<PuzzleProgress>())
    }

    @Test func openingAPictureSavesNothing() throws {
        let model = makeModel()
        model.saveNow()

        #expect(try savedRecords().isEmpty)
    }

    @Test func progressSurvivesReopening() throws {
        let model = makeModel()
        paint([0, 1], in: model)
        model.saveNow()

        let reopened = makeModel()

        #expect(reopened.fillOrder == [0, 1])
        #expect(reopened.session.filledCount == 2)
        #expect(!reopened.isShowingCompletion)

        let record = try #require(try savedRecords().first)
        #expect(record.puzzleID == "test.picture")
        #expect(record.filledCount == 2)
        #expect(record.totalCount == 5)
        #expect(record.isStarted)
        #expect(!record.isComplete)
        #expect(record.completedAt == nil)
    }

    @Test func savingTwiceKeepsOneRecord() throws {
        let model = makeModel()
        paint([0], in: model)
        model.saveNow()
        paint([1], in: model)
        model.saveNow()

        #expect(try savedRecords().count == 1)
        #expect(try savedRecords().first?.filledCount == 2)
    }

    @Test func finishingMarksThePictureComplete() throws {
        let model = makeModel()
        paint([0, 1, 5], in: model)
        model.select(2)
        paint([2, 3], in: model)

        // Finishing saves on its own, without waiting for an explicit save.
        let record = try #require(try savedRecords().first)
        #expect(record.isComplete)
        #expect(record.completedAt != nil)
        #expect(record.fraction == 1)

        // A finished picture opens straight onto its celebration.
        #expect(makeModel().isShowingCompletion)
    }

    @Test func startingOverClearsProgress() throws {
        let model = makeModel()
        paint([0, 1], in: model)
        model.saveNow()

        model.startOver()

        #expect(try savedRecords().isEmpty)
        #expect(model.session.filledCount == 0)
        #expect(model.fillOrder.isEmpty)
        #expect(makeModel().session.filledCount == 0)
    }

    @Test func selectingAColorChangesTheSession() {
        let model = makeModel()
        model.select(2)

        #expect(model.session.selectedNumber == 2)
    }

    @Test func tappingAnotherNumberNudgesItsChip() {
        let model = makeModel()
        model.handleWrongNumberTap(2)
        model.handleWrongNumberTap(2)

        #expect(model.nudgedNumber == 2)
        #expect(model.nudgeCount == 2)
    }
}

@MainActor
struct CustomPuzzleTests {
    private let palette = [RGBColor(r: 1, g: 2, b: 3), RGBColor(r: 250, g: 128, b: 0)]

    @Test func storesAndRebuildsAPicture() throws {
        let custom = CustomPuzzle(title: "Mine", width: 2, height: 2, palette: palette, cells: [1, 2, 2, 1])

        let puzzle = try #require(custom.puzzle)

        #expect(puzzle.id == "custom." + custom.uuid.uuidString)
        #expect(puzzle.title == "Mine")
        #expect(puzzle.category == CustomPuzzle.category)
        #expect(puzzle.palette == palette)
        #expect(puzzle.cells == [1, 2, 2, 1])
    }

    @Test func damagedDataGivesNoPicture() {
        let wrongSize = CustomPuzzle(title: "Bad", width: 3, height: 3, palette: palette, cells: [1, 2])
        #expect(wrongSize.puzzle == nil)

        let badNumber = CustomPuzzle(title: "Bad", width: 1, height: 1, palette: palette, cells: [9])
        #expect(badNumber.puzzle == nil)

        let noColors = CustomPuzzle(title: "Bad", width: 1, height: 1, palette: [], cells: [0])
        #expect(noColors.puzzle == nil)
    }
}
