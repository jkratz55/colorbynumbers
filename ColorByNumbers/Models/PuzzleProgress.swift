import Foundation
import SwiftData

/// How far the family has got with one picture.
///
/// Everything is derived from `fillOrder`: which cells are filled, the gallery
/// thumbnail and the replay. The counts are stored alongside only so the gallery can
/// show progress without decoding it.
@Model
final class PuzzleProgress {
    var puzzleID: String
    /// Cell indices in the order they were filled. See `FillOrderCodec`.
    var fillOrder: Data
    var filledCount: Int
    var totalCount: Int
    var updatedAt: Date
    var completedAt: Date?

    init(puzzleID: String, totalCount: Int) {
        self.puzzleID = puzzleID
        self.fillOrder = Data()
        self.filledCount = 0
        self.totalCount = totalCount
        self.updatedAt = .now
        self.completedAt = nil
    }

    var isComplete: Bool {
        totalCount > 0 && filledCount >= totalCount
    }

    var isStarted: Bool {
        filledCount > 0
    }

    /// From 0 to 1.
    var fraction: Double {
        totalCount > 0 ? min(1, Double(filledCount) / Double(totalCount)) : 0
    }
}
