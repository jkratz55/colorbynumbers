import SwiftUI
import UIKit

/// The celebration when a picture is finished: confetti, a replay of how it was
/// colored, and what to do next.
struct CompletionView: View {
    let puzzle: Puzzle
    let fillOrder: [UInt16]
    let onStartOver: () -> Void
    let onClose: () -> Void

    private enum SaveState {
        case idle, saving, saved
    }

    @Environment(SoundPlayer.self) private var sounds
    @Environment(\.openURL) private var openURL

    @State private var replayRun = 0
    @State private var isConfirmingStartOver = false
    /// The finished picture, enlarged for saving and sharing.
    @State private var exportImage: CGImage?
    @State private var saveState: SaveState = .idle
    @State private var isShowingAccessHelp = false
    @State private var isShowingSaveFailure = false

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
            exportImage = PuzzleRenderer.exportImage(for: puzzle)
        }
        .confirmationDialog("Color this picture again from the start?", isPresented: $isConfirmingStartOver, titleVisibility: .visible) {
            Button("Start over", role: .destructive, action: onStartOver)
            Button("Keep it", role: .cancel) {}
        }
        .alert("Photos is turned off", isPresented: $isShowingAccessHelp) {
            Button("Open Settings") {
                if let settings = URL(string: UIApplication.openSettingsURLString) {
                    openURL(settings)
                }
            }
            Button("Not now", role: .cancel) {}
        } message: {
            Text("To save pictures, ask a grown-up to allow Photos for Color by Numbers in Settings.")
        }
        .alert("The picture could not be saved", isPresented: $isShowingSaveFailure) {
            Button("OK", role: .cancel) {}
        } message: {
            Text("Please try again.")
        }
    }

    // MARK: Buttons

    private var buttons: some View {
        GlassEffectContainer(spacing: 16) {
            // Words when there is room; symbols alone in a narrow window.
            ViewThatFits(in: .horizontal) {
                HStack(spacing: 16) {
                    PillButton(title: "Watch", symbol: "play.fill", action: watch)
                    PillButton(
                        title: saveState == .saved ? "Saved" : "Save",
                        symbol: saveSymbol,
                        isProminent: saveState == .saved,
                        tint: Theme.leaf,
                        action: save
                    )
                    .allowsHitTesting(saveState == .idle)
                    shareButton
                    PillButton(title: "Again", symbol: "arrow.counterclockwise", action: askToStartOver)
                    PillButton(title: "More", symbol: "square.grid.2x2.fill", isProminent: true, action: onClose)
                }

                HStack(spacing: 12) {
                    RoundGlassButton(symbol: "play.fill", label: "Watch", action: watch)
                    RoundGlassButton(
                        symbol: saveSymbol,
                        label: saveState == .saved ? "Saved" : "Save",
                        tint: saveState == .saved ? Theme.leaf : Theme.ink,
                        action: save
                    )
                    .allowsHitTesting(saveState == .idle)
                    shareButton
                    RoundGlassButton(symbol: "arrow.counterclockwise", label: "Again", action: askToStartOver)
                    RoundGlassButton(symbol: "square.grid.2x2.fill", label: "More", tint: Theme.sky, action: onClose)
                }
            }
        }
        .contentTransition(.symbolEffect(.replace))
        .animation(.snappy, value: saveState)
    }

    private var saveSymbol: String {
        saveState == .saved ? "checkmark" : "square.and.arrow.down"
    }

    /// Sharing is mostly for grown-ups, so it stays a small round button.
    @ViewBuilder
    private var shareButton: some View {
        if let exportImage {
            let image = Image(decorative: exportImage, scale: 1)
            ShareLink(item: image, preview: SharePreview(puzzle.title, image: image)) {
                Image(systemName: "square.and.arrow.up")
                    .font(.system(size: 24, weight: .bold))
                    .foregroundStyle(Theme.ink)
                    .frame(width: 64, height: 64)
                    .contentShape(.circle)
            }
            .buttonStyle(.plain)
            .glassEffect(.regular.interactive(), in: .circle)
            .accessibilityLabel("Share")
        }
    }

    // MARK: Actions

    private func watch() {
        replayRun += 1
    }

    private func askToStartOver() {
        isConfirmingStartOver = true
    }

    /// Puts the finished picture into the photo library.
    private func save() {
        guard saveState == .idle, let exportImage else { return }
        saveState = .saving
        Task {
            do {
                try await PhotoSaver.save(exportImage)
                saveState = .saved
                sounds.playSaved()
            } catch PhotoSaver.Failure.notAllowed {
                saveState = .idle
                isShowingAccessHelp = true
            } catch {
                saveState = .idle
                isShowingSaveFailure = true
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
    /// Prominent buttons are filled with `tint` and use white text.
    var isProminent = false
    var tint: Color = Theme.sky
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            PillLabel(title: title, symbol: symbol, isProminent: isProminent)
        }
        .buttonStyle(.plain)
        .glassEffect(isProminent ? .regular.tint(tint).interactive() : .regular.interactive(), in: .capsule)
    }
}
