import SwiftUI

/// The celebration when a picture is finished: confetti, a replay of how it was
/// colored, and what to do next.
struct CompletionView: View {
    let puzzle: Puzzle
    let fillOrder: [UInt16]
    let onStartOver: () -> Void
    let onClose: () -> Void

    @State private var replayRun = 0
    @State private var isConfirmingStartOver = false
    @State private var shareImage: Image?

    var body: some View {
        ZStack {
            Rectangle()
                .fill(.ultraThinMaterial)
                .ignoresSafeArea()

            VStack(spacing: 26) {
                Text("You did it!")
                    .font(Theme.title(52))
                    .foregroundStyle(Theme.ink)

                ReplayView(puzzle: puzzle, fillOrder: fillOrder, run: replayRun)
                    .padding(22)
                    .background(.white, in: .rect(cornerRadius: 34, style: .continuous))
                    .shadow(color: Theme.ink.opacity(0.2), radius: 24, y: 12)
                    .frame(maxWidth: 560, maxHeight: 560)

                buttons
            }
            .padding(28)

            ConfettiView()
                .ignoresSafeArea()
        }
        .task {
            if let image = PuzzleRenderer.exportImage(for: puzzle) {
                shareImage = Image(decorative: image, scale: 1)
            }
        }
        .confirmationDialog("Color this picture again from the start?", isPresented: $isConfirmingStartOver, titleVisibility: .visible) {
            Button("Start over", role: .destructive, action: onStartOver)
            Button("Keep it", role: .cancel) {}
        }
    }

    private var buttons: some View {
        GlassEffectContainer(spacing: 16) {
            HStack(spacing: 16) {
                PillButton(title: "Watch", symbol: "play.fill") {
                    replayRun += 1
                }

                if let shareImage {
                    ShareLink(item: shareImage, preview: SharePreview(puzzle.title, image: shareImage)) {
                        PillLabel(title: "Share", symbol: "square.and.arrow.up")
                    }
                    .buttonStyle(.plain)
                    .glassEffect(.regular.interactive(), in: .capsule)
                }

                PillButton(title: "Again", symbol: "arrow.counterclockwise") {
                    isConfirmingStartOver = true
                }

                PillButton(title: "More", symbol: "square.grid.2x2.fill", isProminent: true, action: onClose)
            }
        }
    }
}

/// Re-colors the picture cell by cell, in the order the child filled it.
struct ReplayView: View {
    let puzzle: Puzzle
    let fillOrder: [UInt16]
    /// Change this to play again.
    let run: Int

    @State private var image: CGImage?

    private static let frameInterval: Duration = .milliseconds(33)

    var body: some View {
        ZStack {
            if let image {
                Image(decorative: image, scale: 1)
                    .interpolation(.none)
                    .resizable()
                    .aspectRatio(CGFloat(puzzle.width) / CGFloat(puzzle.height), contentMode: .fit)
            } else {
                Color.clear
                    .aspectRatio(CGFloat(puzzle.width) / CGFloat(puzzle.height), contentMode: .fit)
            }
        }
        .task(id: run) {
            await play()
        }
        .accessibilityLabel(puzzle.title)
    }

    private func play() async {
        let order = fillOrder.map(Int.init).filter { $0 < puzzle.cells.count }
        guard !order.isEmpty else {
            image = PuzzleRenderer.image(for: puzzle, filled: nil)
            return
        }

        // Short pictures take a couple of seconds; big ones are capped so nobody waits.
        let seconds = min(6, max(2, Double(order.count) / 160))
        let frames = max(1, Int(seconds * 30))
        var pixels = PuzzleRenderer.pixels(
            for: puzzle,
            filled: [Bool](repeating: false, count: puzzle.cells.count)
        )
        var applied = 0

        for frame in 0...frames {
            let target = order.count * frame / frames
            while applied < target {
                PuzzleRenderer.write(cell: order[applied], of: puzzle, isFilled: true, selectedNumber: nil, into: &pixels)
                applied += 1
            }
            image = PuzzleRenderer.makeImage(width: puzzle.width, height: puzzle.height, pixels: pixels)
            try? await Task.sleep(for: Self.frameInterval)
            if Task.isCancelled { return }
        }
    }
}

struct PillLabel: View {
    let title: String
    let symbol: String
    var isProminent = false

    var body: some View {
        Label(title, systemImage: symbol)
            .font(Theme.label(22))
            .foregroundStyle(isProminent ? .white : Theme.ink)
            .padding(.horizontal, 24)
            .frame(height: 64)
            .contentShape(.capsule)
    }
}

/// A large capsule button with a symbol and a word.
struct PillButton: View {
    let title: String
    let symbol: String
    var isProminent = false
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            PillLabel(title: title, symbol: symbol, isProminent: isProminent)
        }
        .buttonStyle(.plain)
        .glassEffect(isProminent ? .regular.tint(Theme.sky).interactive() : .regular.interactive(), in: .capsule)
    }
}
