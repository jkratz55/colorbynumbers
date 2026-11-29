import CoreGraphics

/// Turns finger movement into the grid cells a round brush touches.
///
/// All coordinates are in cell units: cell `(column, row)` covers the square from
/// `(column, row)` to `(column + 1, row + 1)`.
nonisolated enum StrokeRasterizer {
    /// The brush is stamped along the segment at this spacing. A moving brush is
    /// never treated as narrower than half of it, so no cell the finger crosses can
    /// slip between two stamps.
    private static let stampSpacing: CGFloat = 0.25

    /// Every cell the brush overlaps while moving in a straight line from `start` to `end`.
    /// The cell directly under the brush centre is always included, however small the brush.
    static func cells(
        from start: CGPoint,
        to end: CGPoint,
        radius: CGFloat,
        columns: Int,
        rows: Int
    ) -> [Int] {
        guard columns > 0, rows > 0 else { return [] }
        let radius = max(radius, stampSpacing / 2)

        var seen = Set<Int>()
        var result: [Int] = []
        let length = hypot(end.x - start.x, end.y - start.y)
        let steps = max(1, Int((length / stampSpacing).rounded(.up)))

        for step in 0...steps {
            let t = CGFloat(step) / CGFloat(steps)
            let point = CGPoint(
                x: start.x + (end.x - start.x) * t,
                y: start.y + (end.y - start.y) * t
            )
            stamp(at: point, radius: radius, columns: columns, rows: rows) { index in
                if seen.insert(index).inserted {
                    result.append(index)
                }
            }
        }
        return result
    }

    /// Every cell a brush resting at `point` overlaps.
    static func cells(at point: CGPoint, radius: CGFloat, columns: Int, rows: Int) -> [Int] {
        cells(from: point, to: point, radius: radius, columns: columns, rows: rows)
    }

    private static func stamp(
        at point: CGPoint,
        radius: CGFloat,
        columns: Int,
        rows: Int,
        visit: (Int) -> Void
    ) {
        let radius = max(radius, 0)
        let minColumn = max(0, Int((point.x - radius).rounded(.down)))
        let maxColumn = min(columns - 1, Int((point.x + radius).rounded(.down)))
        let minRow = max(0, Int((point.y - radius).rounded(.down)))
        let maxRow = min(rows - 1, Int((point.y + radius).rounded(.down)))
        guard minColumn <= maxColumn, minRow <= maxRow else { return }

        for row in minRow...maxRow {
            for column in minColumn...maxColumn {
                // Distance from the brush centre to the nearest point of the cell.
                let dx = max(CGFloat(column) - point.x, 0, point.x - CGFloat(column + 1))
                let dy = max(CGFloat(row) - point.y, 0, point.y - CGFloat(row + 1))
                if dx * dx + dy * dy <= radius * radius {
                    visit(row * columns + column)
                }
            }
        }
    }
}
