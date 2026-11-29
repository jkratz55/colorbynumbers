import Foundation

/// The on-disk form of a bundled picture. It is meant to be written by hand:
///
/// ```json
/// {
///   "id": "heart",
///   "title": "Heart",
///   "category": "nature",
///   "palette": { "r": "#E53935", "p": "#F8BBD0" },
///   "rows": [
///     ".rr.rr.",
///     "rrprrrr",
///     ".rrrrr.",
///     "..rrr..",
///     "...r..."
///   ]
/// }
/// ```
///
/// Each character in `rows` is a palette key, or `.` for an empty cell. Colors are
/// numbered in the order they first appear, reading left to right, top to bottom.
/// With `"mirror": true` every row is extended with its own reflection, so only the
/// left half of a symmetric picture needs drawing.
nonisolated struct PuzzleFile: Codable, Equatable, Sendable {
    static let emptySymbol: Character = "."

    var id: String
    var title: String
    var category: String
    var palette: [String: String]
    var rows: [String]
    var mirror: Bool?

    nonisolated enum ValidationError: Error, Equatable {
        case noRows
        case raggedRow(row: Int, expected: Int, found: Int)
        case unknownSymbol(String, row: Int)
        case badPaletteKey(String)
        case badColor(key: String, value: String)
        case unusedColor(key: String)
        case tooManyColors(Int)
        case tooLarge(width: Int, height: Int)
        case nothingToPaint
    }

    /// Validates the file and builds the puzzle. `idPrefix` namespaces the id so
    /// bundled pictures can never collide with ones made on the device.
    func makePuzzle(idPrefix: String = "builtin.") throws -> Puzzle {
        var grid = rows.map(Array.init)
        if mirror == true {
            grid = grid.map { $0 + $0.reversed() }
        }

        guard let width = grid.first?.count, width > 0 else {
            throw ValidationError.noRows
        }
        for (row, symbols) in grid.enumerated() where symbols.count != width {
            throw ValidationError.raggedRow(row: row, expected: width, found: symbols.count)
        }
        guard width * grid.count <= Puzzle.maxCellCount else {
            throw ValidationError.tooLarge(width: width, height: grid.count)
        }
        guard palette.count <= Puzzle.maxColorCount else {
            throw ValidationError.tooManyColors(palette.count)
        }

        var colors: [Character: RGBColor] = [:]
        for (key, value) in palette {
            guard key.count == 1, let symbol = key.first, symbol != Self.emptySymbol else {
                throw ValidationError.badPaletteKey(key)
            }
            guard let color = RGBColor(hex: value) else {
                throw ValidationError.badColor(key: key, value: value)
            }
            colors[symbol] = color
        }

        var numbers: [Character: UInt8] = [:]
        var orderedPalette: [RGBColor] = []
        var cells: [UInt8] = []
        cells.reserveCapacity(width * grid.count)

        for (row, symbols) in grid.enumerated() {
            for symbol in symbols {
                if symbol == Self.emptySymbol {
                    cells.append(0)
                } else if let number = numbers[symbol] {
                    cells.append(number)
                } else if let color = colors[symbol] {
                    orderedPalette.append(color)
                    let number = UInt8(orderedPalette.count)
                    numbers[symbol] = number
                    cells.append(number)
                } else {
                    throw ValidationError.unknownSymbol(String(symbol), row: row)
                }
            }
        }

        guard !orderedPalette.isEmpty else {
            throw ValidationError.nothingToPaint
        }
        if let unused = colors.keys.filter({ numbers[$0] == nil }).sorted().first {
            throw ValidationError.unusedColor(key: String(unused))
        }

        return Puzzle(
            id: idPrefix + id,
            title: title,
            category: category,
            width: width,
            height: grid.count,
            palette: orderedPalette,
            cells: cells
        )
    }

    static func decode(_ data: Data) throws -> PuzzleFile {
        try JSONDecoder().decode(PuzzleFile.self, from: data)
    }
}
