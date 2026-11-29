import Foundation

/// An 8-bit sRGB color.
nonisolated struct RGBColor: Hashable, Sendable {
    var r: UInt8
    var g: UInt8
    var b: UInt8

    static let white = RGBColor(r: 255, g: 255, b: 255)
    static let black = RGBColor(r: 0, g: 0, b: 0)

    init(r: UInt8, g: UInt8, b: UInt8) {
        self.r = r
        self.g = g
        self.b = b
    }

    /// Parses `#RRGGBB` or `RRGGBB`.
    init?(hex: String) {
        var text = Substring(hex)
        if text.hasPrefix("#") { text = text.dropFirst() }
        guard text.count == 6, text.allSatisfy(\.isHexDigit), let value = UInt32(text, radix: 16) else {
            return nil
        }
        self.init(
            r: UInt8((value >> 16) & 0xFF),
            g: UInt8((value >> 8) & 0xFF),
            b: UInt8(value & 0xFF)
        )
    }

    var hex: String {
        String(format: "#%02X%02X%02X", r, g, b)
    }

    /// Relative luminance, from 0 (black) to 1 (white).
    var luminance: Double {
        func linear(_ component: UInt8) -> Double {
            let value = Double(component) / 255
            return value <= 0.04045 ? value / 12.92 : pow((value + 0.055) / 1.055, 2.4)
        }
        return 0.2126 * linear(r) + 0.7152 * linear(g) + 0.0722 * linear(b)
    }

    /// Whether dark text reads better than light text on top of this color.
    var prefersDarkText: Bool {
        luminance > 0.42
    }
}
