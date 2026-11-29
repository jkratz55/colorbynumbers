#if DEBUG
import Foundation

extension Puzzle {
    /// A generated board of rings and checks, for trying out large grids.
    nonisolated static func debugBoard(side: Int, colors: Int = 20) -> Puzzle {
        let palette = (0..<colors).map { index -> RGBColor in
            let hue = Double(index) / Double(colors) * 6
            let x = UInt8((1 - abs(hue.truncatingRemainder(dividingBy: 2) - 1)) * 200 + 40)
            switch Int(hue) {
            case 0: return RGBColor(r: 240, g: x, b: 40)
            case 1: return RGBColor(r: x, g: 240, b: 40)
            case 2: return RGBColor(r: 40, g: 240, b: x)
            case 3: return RGBColor(r: 40, g: x, b: 240)
            case 4: return RGBColor(r: x, g: 40, b: 240)
            default: return RGBColor(r: 240, g: 40, b: x)
            }
        }

        let centre = Double(side - 1) / 2
        var cells: [UInt8] = []
        cells.reserveCapacity(side * side)
        for row in 0..<side {
            for column in 0..<side {
                let ring = Int((hypot(Double(column) - centre, Double(row) - centre) / 2).rounded())
                let check = (column / 4 + row / 4) % 2
                cells.append(UInt8((ring + check * 3) % colors + 1))
            }
        }

        return Puzzle(
            id: "debug.board.\(side)",
            title: "Test board",
            category: "debug",
            width: side,
            height: side,
            palette: palette,
            cells: cells
        )
    }
}
#endif
