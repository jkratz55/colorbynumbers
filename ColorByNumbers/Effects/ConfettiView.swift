import SwiftUI

/// A burst of paper confetti that falls once across whatever it covers.
struct ConfettiView: View {
    private struct Piece {
        var x: Double          // 0...1 across the width
        var delay: Double
        var fallSpeed: Double
        var sway: Double
        var swayRate: Double
        var phase: Double
        var spin: Double
        var size: Double
        var color: Color
    }

    private static let colors: [Color] = [Theme.sun, Theme.coral, Theme.leaf, Theme.sky, Theme.grape, .white]
    private static let lifetime: Double = 7

    @State private var pieces: [Piece] = ConfettiView.makePieces(count: 150)
    @State private var start = Date()
    @State private var isFinished = false

    var body: some View {
        TimelineView(.animation(paused: isFinished)) { timeline in
            Canvas { context, size in
                let elapsed = timeline.date.timeIntervalSince(start)
                for piece in pieces {
                    let time = elapsed - piece.delay
                    guard time > 0 else { continue }

                    let y = -30 + piece.fallSpeed * time + 90 * time * time
                    guard y < size.height + 40 else { continue }
                    let x = piece.x * size.width + sin(time * piece.swayRate + piece.phase) * piece.sway

                    var layer = context
                    layer.translateBy(x: x, y: y)
                    layer.rotate(by: .radians(time * piece.spin + piece.phase))
                    // Squash one axis back and forth so the paper appears to tumble.
                    let flutter = abs(cos(time * piece.spin * 1.7 + piece.phase))
                    let rect = CGRect(
                        x: -piece.size / 2,
                        y: -piece.size * 0.3 * flutter,
                        width: piece.size,
                        height: piece.size * 0.6 * flutter + 1
                    )
                    layer.fill(Path(roundedRect: rect, cornerRadius: 2), with: .color(piece.color))
                }
            }
        }
        .allowsHitTesting(false)
        .accessibilityHidden(true)
        .task {
            try? await Task.sleep(for: .seconds(Self.lifetime))
            isFinished = true
        }
    }

    private static func makePieces(count: Int) -> [Piece] {
        (0..<count).map { _ in
            Piece(
                x: .random(in: 0...1),
                delay: .random(in: 0...1.4),
                fallSpeed: .random(in: 120...320),
                sway: .random(in: 10...46),
                swayRate: .random(in: 1.5...4),
                phase: .random(in: 0...(2 * .pi)),
                spin: .random(in: -5...5),
                size: .random(in: 10...18),
                color: colors.randomElement() ?? .white
            )
        }
    }
}
