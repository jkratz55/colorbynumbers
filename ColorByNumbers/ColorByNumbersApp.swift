import SwiftData
import SwiftUI

@main
struct ColorByNumbersApp: App {
    private let container: ModelContainer
    @State private var library = PuzzleLibrary()
    @State private var sounds = SoundPlayer()

    init() {
        // UI tests start from a clean, temporary store every time.
        let isUITesting = ProcessInfo.processInfo.arguments.contains("-uiTesting")
        container = AppStore.makeContainer(inMemory: isUITesting)
    }

    var body: some Scene {
        WindowGroup {
            RootView()
                .environment(library)
                .environment(sounds)
        }
        .modelContainer(container)
    }
}
