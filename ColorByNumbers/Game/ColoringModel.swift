import Foundation
import Observation
import SwiftData

/// Everything the coloring screen does besides drawing: loading and saving
/// progress, sounds, moving on to the next color, hints and the finish.
@Observable
final class ColoringModel {
    let puzzle: Puzzle
    private(set) var session: ColoringSession

    /// True once the picture is finished and the celebration should show.
    private(set) var isShowingCompletion = false
    /// The chip to draw attention to, and a counter that changes on every nudge.
    private(set) var nudgedNumber = 0
    private(set) var nudgeCount = 0
    /// Changes whenever the board must be rebuilt from scratch (after "start over").
    private(set) var boardGeneration = 0

    @ObservationIgnored let board = BoardProxy()

    @ObservationIgnored private let context: ModelContext
    @ObservationIgnored private let sounds: SoundPlayer
    @ObservationIgnored private var record: PuzzleProgress?
    @ObservationIgnored private var hasUnsavedChanges = false
    @ObservationIgnored private var saveTask: Task<Void, Never>?
    @ObservationIgnored private var advanceTask: Task<Void, Never>?

    /// How long after a stroke ends before progress is written to disk.
    private static let saveDelay: Duration = .milliseconds(800)
    /// The pause between finishing a color and jumping to the next one.
    private static let advanceDelay: Duration = .milliseconds(500)
    private static let celebrationDelay: Duration = .milliseconds(700)

    init(puzzle: Puzzle, context: ModelContext, sounds: SoundPlayer) {
        self.puzzle = puzzle
        self.context = context
        self.sounds = sounds

        let record = Self.fetchRecord(for: puzzle.id, in: context)
        self.record = record
        let saved = record.map { FillOrderCodec.decode($0.fillOrder) } ?? []
        self.session = ColoringSession(puzzle: puzzle, fillOrder: saved)
        self.isShowingCompletion = session.isComplete
    }

    /// The fill order so far, for the replay.
    var fillOrder: [UInt16] {
        session.fillOrder
    }

    // MARK: Playing

    func select(_ number: Int) {
        guard number != session.selectedNumber else { return }
        advanceTask?.cancel()
        session.select(number)
        sounds.playSelect()
    }

    func handleFill(_ result: ColoringSession.FillResult) {
        hasUnsavedChanges = true
        sounds.playPop()

        if result.finishedPuzzle {
            finishPicture()
        } else if let finished = result.finishedNumber {
            sounds.playColorDone()
            advance(after: finished)
        }
    }

    func handleWrongNumberTap(_ number: Int) {
        nudgedNumber = number
        nudgeCount += 1
        sounds.playNudge()
    }

    func handleStrokeEnded() {
        sounds.endStroke()
        scheduleSave()
    }

    /// Shows the child where a cell of the selected color is still waiting.
    func showHint() {
        if session.isFinished(session.selectedNumber),
           let next = session.nextUnfinishedNumber(after: session.selectedNumber) {
            session.select(next)
        }
        let center = board.centerCell ?? (puzzle.width / 2, puzzle.height / 2)
        guard let cell = session.hintCell(nearColumn: center.column, row: center.row) else { return }
        sounds.playSelect()
        board.showHint(cell: cell)
    }

    private func advance(after finished: Int) {
        advanceTask?.cancel()
        advanceTask = Task { [weak self] in
            try? await Task.sleep(for: Self.advanceDelay)
            guard !Task.isCancelled, let self, self.session.selectedNumber == finished,
                  let next = self.session.nextUnfinishedNumber(after: finished)
            else { return }
            self.session.select(next)
        }
    }

    private func finishPicture() {
        advanceTask?.cancel()
        sounds.playPictureDone()
        saveNow()
        board.zoomToFit()
        Task { [weak self] in
            try? await Task.sleep(for: Self.celebrationDelay)
            self?.isShowingCompletion = true
        }
    }

    /// Wipes this picture's progress so it can be colored again.
    func startOver() {
        saveTask?.cancel()
        advanceTask?.cancel()
        if let record {
            context.delete(record)
            try? context.save()
            self.record = nil
        }
        hasUnsavedChanges = false
        session = ColoringSession(puzzle: puzzle)
        isShowingCompletion = false
        boardGeneration += 1
    }

    // MARK: Saving

    private func scheduleSave() {
        guard hasUnsavedChanges else { return }
        saveTask?.cancel()
        saveTask = Task { [weak self] in
            try? await Task.sleep(for: Self.saveDelay)
            guard !Task.isCancelled else { return }
            self?.saveNow()
        }
    }

    /// Writes progress to disk straight away. Safe to call at any time.
    func saveNow() {
        saveTask?.cancel()
        saveTask = nil
        guard hasUnsavedChanges else { return }

        let record = self.record ?? {
            let created = PuzzleProgress(puzzleID: puzzle.id, totalCount: puzzle.paintableCount)
            context.insert(created)
            self.record = created
            return created
        }()

        record.fillOrder = FillOrderCodec.encode(session.fillOrder)
        record.filledCount = session.filledCount
        record.totalCount = puzzle.paintableCount
        record.updatedAt = .now
        if session.isComplete, record.completedAt == nil {
            record.completedAt = .now
        }

        do {
            try context.save()
            hasUnsavedChanges = false
        } catch {
            // Keep the changes flagged so the next save tries again.
        }
    }

    private static func fetchRecord(for puzzleID: String, in context: ModelContext) -> PuzzleProgress? {
        var descriptor = FetchDescriptor<PuzzleProgress>(
            predicate: #Predicate { $0.puzzleID == puzzleID },
            sortBy: [SortDescriptor(\.updatedAt, order: .reverse)]
        )
        descriptor.fetchLimit = 1
        return try? context.fetch(descriptor).first
    }
}
