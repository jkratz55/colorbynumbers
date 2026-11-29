import SwiftUI

/// The gallery, with the coloring screen laid over it while a picture is open.
///
/// This deliberately avoids a navigation stack: its swipe-back gesture would fight
/// with a finger painting across the board.
struct RootView: View {
    @Environment(PuzzleLibrary.self) private var library
    @State private var openPuzzle: Puzzle?

    var body: some View {
        ZStack {
            GalleryView(onOpen: open)

            if let openPuzzle {
                ColoringView(puzzle: openPuzzle, onClose: close)
                    .id(openPuzzle.id)
                    .transition(.asymmetric(
                        insertion: .opacity.combined(with: .scale(scale: 1.05)),
                        removal: .opacity
                    ))
                    .zIndex(1)
            }
        }
        .preferredColorScheme(.light)
        .onAppear(perform: applyLaunchOptions)
    }

    private func open(_ puzzle: Puzzle) {
        withAnimation(.smooth(duration: 0.35)) {
            openPuzzle = puzzle
        }
    }

    private func close() {
        withAnimation(.smooth(duration: 0.3)) {
            openPuzzle = nil
        }
    }

    /// Development shortcuts: `-openPuzzle <id>` jumps straight into a picture and
    /// `-debugBoard <side>` opens a generated stress-test board.
    private func applyLaunchOptions() {
        #if DEBUG
        let defaults = UserDefaults.standard
        if let id = defaults.string(forKey: "openPuzzle"), let puzzle = library.puzzle(withID: id) {
            openPuzzle = puzzle
        } else if case let side = defaults.integer(forKey: "debugBoard"), side > 1 {
            openPuzzle = .debugBoard(side: min(side, 200))
        }
        #endif
    }
}
