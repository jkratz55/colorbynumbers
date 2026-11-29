import Foundation

/// How demanding a picture is for a child, judged by its size.
nonisolated enum Difficulty: Int, Sendable, CaseIterable {
    case easy
    case medium
    case hard

    init(longestSide: Int) {
        if longestSide <= 16 {
            self = .easy
        } else if longestSide <= 28 {
            self = .medium
        } else {
            self = .hard
        }
    }
}

/// An immutable color-by-number picture: a grid where every cell is either empty
/// or carries the number of the color it should be painted with.
nonisolated struct Puzzle: Identifiable, Equatable, Sendable {
    /// Cell indices are saved as 16-bit values, which caps the grid size.
    static let maxCellCount = Int(UInt16.max)
    static let maxColorCount = 99

    let id: String
    let title: String
    let category: String
    let width: Int
    let height: Int
    /// Number `n` (1-based) is painted with `palette[n - 1]`.
    let palette: [RGBColor]
    /// Row-major. `0` is an empty cell; anything else is a number in `1...palette.count`.
    let cells: [UInt8]
    /// How many cells carry each number. Index 0 counts the empty cells.
    let counts: [Int]

    init(
        id: String,
        title: String,
        category: String,
        width: Int,
        height: Int,
        palette: [RGBColor],
        cells: [UInt8]
    ) {
        precondition(width > 0 && height > 0, "A puzzle needs at least one cell")
        precondition(cells.count == width * height, "cells must hold width × height entries")
        precondition(cells.count <= Self.maxCellCount, "Puzzle is too large")
        precondition(palette.count <= Self.maxColorCount, "Too many colors")

        var counts = [Int](repeating: 0, count: palette.count + 1)
        for cell in cells {
            precondition(Int(cell) <= palette.count, "Cell refers to a color that is not in the palette")
            counts[Int(cell)] += 1
        }

        self.id = id
        self.title = title
        self.category = category
        self.width = width
        self.height = height
        self.palette = palette
        self.cells = cells
        self.counts = counts
    }

    /// The number of cells that can be painted.
    var paintableCount: Int {
        cells.count - counts[0]
    }

    var difficulty: Difficulty {
        Difficulty(longestSide: max(width, height))
    }

    func number(at index: Int) -> Int {
        Int(cells[index])
    }

    func color(for number: Int) -> RGBColor {
        palette[number - 1]
    }

    func index(column: Int, row: Int) -> Int {
        row * width + column
    }
}

/// Converts between the in-memory fill order and its compact saved form
/// (little-endian 16-bit cell indices).
nonisolated enum FillOrderCodec {
    static func encode(_ order: [UInt16]) -> Data {
        var data = Data(capacity: order.count * 2)
        for index in order {
            data.append(UInt8(truncatingIfNeeded: index))
            data.append(UInt8(truncatingIfNeeded: index >> 8))
        }
        return data
    }

    static func decode(_ data: Data) -> [UInt16] {
        var order: [UInt16] = []
        order.reserveCapacity(data.count / 2)
        var iterator = data.makeIterator()
        while let low = iterator.next(), let high = iterator.next() {
            order.append(UInt16(low) | (UInt16(high) << 8))
        }
        return order
    }

    /// Which cells are filled after applying the first `count` entries of `order`.
    /// Entries that do not point at a paintable cell are ignored.
    static func filledMask(for puzzle: Puzzle, order: [UInt16], count: Int? = nil) -> [Bool] {
        var filled = [Bool](repeating: false, count: puzzle.cells.count)
        for index in order.prefix(count ?? order.count) {
            let cell = Int(index)
            if cell < filled.count, puzzle.cells[cell] != 0 {
                filled[cell] = true
            }
        }
        return filled
    }
}
