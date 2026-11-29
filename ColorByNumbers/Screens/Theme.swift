import SwiftUI

extension Color {
    init(_ color: RGBColor) {
        self.init(
            .sRGB,
            red: Double(color.r) / 255,
            green: Double(color.g) / 255,
            blue: Double(color.b) / 255,
            opacity: 1
        )
    }
}

/// The app's look: warm paper, dark ink, a few bright accents.
enum Theme {
    static let ink = Color(red: 0.15, green: 0.17, blue: 0.29)
    static let softInk = Color(red: 0.38, green: 0.41, blue: 0.54)
    static let sun = Color(red: 1.0, green: 0.76, blue: 0.16)
    static let coral = Color(red: 1.0, green: 0.44, blue: 0.38)
    static let leaf = Color(red: 0.24, green: 0.76, blue: 0.48)
    static let sky = Color(red: 0.30, green: 0.62, blue: 0.98)
    static let grape = Color(red: 0.58, green: 0.42, blue: 0.94)

    /// Behind the gallery.
    static let galleryBackground = LinearGradient(
        colors: [
            Color(red: 1.0, green: 0.96, blue: 0.88),
            Color(red: 0.93, green: 0.95, blue: 1.0),
        ],
        startPoint: .top,
        endPoint: .bottom
    )

    /// Behind the board: calm, so the paper and its colors stand out.
    static let boardBackground = LinearGradient(
        colors: [
            Color(red: 0.84, green: 0.90, blue: 0.99),
            Color(red: 0.90, green: 0.86, blue: 0.98),
        ],
        startPoint: .topLeading,
        endPoint: .bottomTrailing
    )

    static func title(_ size: CGFloat) -> Font {
        .system(size: size, weight: .heavy, design: .rounded)
    }

    static func label(_ size: CGFloat) -> Font {
        .system(size: size, weight: .bold, design: .rounded)
    }
}

/// A round floating button with a single symbol, sized for small fingers.
struct RoundGlassButton: View {
    let symbol: String
    let label: String
    var tint: Color = Theme.ink
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            Image(systemName: symbol)
                .font(.system(size: 24, weight: .bold))
                .foregroundStyle(tint)
                .frame(width: 60, height: 60)
                .contentShape(.circle)
        }
        .buttonStyle(.plain)
        .glassEffect(.regular.interactive(), in: .circle)
        .accessibilityLabel(label)
    }
}
