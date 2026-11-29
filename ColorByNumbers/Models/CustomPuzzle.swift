import Foundation
import SwiftData

/// A picture made on this iPad from a photo. Only the finished grid is kept; the
/// photo itself is never stored.
@Model
final class CustomPuzzle {
    static let category = "mine"
    static let idPrefix = "custom."

    var uuid: UUID
    var title: String
    var width: Int
    var height: Int
    /// Three bytes (red, green, blue) per color.
    var palette: Data
    /// One byte per cell, row by row: the cell's number.
    var cells: Data
    var createdAt: Date

    init(title: String, width: Int, height: Int, palette: [RGBColor], cells: [UInt8]) {
        self.uuid = UUID()
        self.title = title
        self.width = width
        self.height = height
        self.palette = Data(palette.flatMap { [$0.r, $0.g, $0.b] })
        self.cells = Data(cells)
        self.createdAt = .now
    }

    var puzzleID: String {
        Self.idPrefix + uuid.uuidString
    }

    /// The playable picture, or `nil` if the stored data does not add up.
    var puzzle: Puzzle? {
        let bytes = [UInt8](palette)
        let colors = stride(from: 0, to: bytes.count - bytes.count % 3, by: 3).map {
            RGBColor(r: bytes[$0], g: bytes[$0 + 1], b: bytes[$0 + 2])
        }
        let cells = [UInt8](cells)
        guard width > 0, height > 0, cells.count == width * height,
              cells.count <= Puzzle.maxCellCount,
              !colors.isEmpty, colors.count <= Puzzle.maxColorCount,
              cells.allSatisfy({ Int($0) <= colors.count })
        else { return nil }

        return Puzzle(
            id: puzzleID,
            title: title,
            category: Self.category,
            width: width,
            height: height,
            palette: colors,
            cells: cells
        )
    }
}
