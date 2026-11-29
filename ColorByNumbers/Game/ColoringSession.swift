import Foundation
import Observation

/// The state and rules of one picture being colored.
///
/// A cell can only ever be filled with its own color, so there are no mistakes and
/// nothing to undo. The order cells were filled in is kept: it is what gets saved,
/// and it drives the replay when the picture is finished.
@Observable
final class ColoringSession {
    /// What a painting gesture achieved.
    struct FillResult: Equatable {
        /// Cells that were filled by this call, in order.
        var cells: [Int] = []
        /// Set when this call used up the last cell of the selected color.
        var finishedNumber: Int?
        /// Set when this call completed the picture.
        var finishedPuzzle = false
    }

    let puzzle: Puzzle

    private(set) var selectedNumber: Int
    /// Cells still to fill for each number. Index 0 is unused.
    private(set) var remaining: [Int]
    private(set) var filledCount: Int

    // Painting touches these many times a second, so SwiftUI does not observe them.
    @ObservationIgnored private(set) var filled: [Bool]
    @ObservationIgnored private(set) var fillOrder: [UInt16]

    init(puzzle: Puzzle, fillOrder savedOrder: [UInt16] = []) {
        self.puzzle = puzzle

        var filled = [Bool](repeating: false, count: puzzle.cells.count)
        var order: [UInt16] = []
        var remaining = puzzle.counts
        remaining[0] = 0

        // Saved data is only trusted as far as it makes sense for this picture.
        for index in savedOrder {
            let cell = Int(index)
            guard cell < filled.count, !filled[cell], puzzle.cells[cell] != 0 else { continue }
            filled[cell] = true
            order.append(index)
            remaining[Int(puzzle.cells[cell])] -= 1
        }

        self.filled = filled
        self.fillOrder = order
        self.remaining = remaining
        self.filledCount = order.count
        self.selectedNumber = remaining.firstIndex(where: { $0 > 0 }) ?? 1
    }

    var isComplete: Bool {
        filledCount == puzzle.paintableCount
    }

    /// From 0 to 1.
    var progress: Double {
        puzzle.paintableCount == 0 ? 1 : Double(filledCount) / Double(puzzle.paintableCount)
    }

    func isFinished(_ number: Int) -> Bool {
        !remaining.indices.contains(number) || remaining[number] == 0
    }

    func select(_ number: Int) {
        guard number >= 1, number <= puzzle.palette.count else { return }
        selectedNumber = number
    }

    /// Fills those of `candidates` that are still empty and carry the selected number.
    @discardableResult
    func fill(_ candidates: [Int]) -> FillResult {
        var result = FillResult()
        let number = selectedNumber
        guard remaining.indices.contains(number), remaining[number] > 0 else { return result }

        for cell in candidates {
            guard cell >= 0, cell < filled.count, !filled[cell], Int(puzzle.cells[cell]) == number else {
                continue
            }
            filled[cell] = true
            fillOrder.append(UInt16(cell))
            result.cells.append(cell)
        }

        guard !result.cells.isEmpty else { return result }
        remaining[number] -= result.cells.count
        filledCount += result.cells.count
        if remaining[number] == 0 {
            result.finishedNumber = number
        }
        result.finishedPuzzle = isComplete
        return result
    }

    /// The next number that still has cells to fill, searching upward from `number`
    /// and wrapping around. `nil` once the picture is complete.
    func nextUnfinishedNumber(after number: Int) -> Int? {
        let count = puzzle.palette.count
        guard count > 0 else { return nil }
        for offset in 1...count {
            let candidate = (number - 1 + offset) % count + 1
            if remaining[candidate] > 0 {
                return candidate
            }
        }
        return nil
    }

    /// An unfilled cell of the selected color, the closest one to the given position.
    func hintCell(nearColumn column: Int, row: Int) -> Int? {
        let number = UInt8(selectedNumber)
        var best: Int?
        var bestDistance = Int.max
        for cell in puzzle.cells.indices where puzzle.cells[cell] == number && !filled[cell] {
            let dx = cell % puzzle.width - column
            let dy = cell / puzzle.width - row
            let distance = dx * dx + dy * dy
            if distance < bestDistance {
                bestDistance = distance
                best = cell
            }
        }
        return best
    }
}
