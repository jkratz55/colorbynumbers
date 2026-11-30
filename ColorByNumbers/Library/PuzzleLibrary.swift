import Foundation
import Observation

/// A shelf in the gallery.
struct PuzzleCategory: Identifiable, Hashable {
    let id: String
    let title: String
    /// SF Symbol name.
    let symbol: String
}

/// The pictures that ship with the app: every `puzzle-*.json` in the bundle.
@Observable
final class PuzzleLibrary {
    static let filePrefix = "puzzle-"

    static let categories: [PuzzleCategory] = [
        PuzzleCategory(id: "animals", title: "Animals", symbol: "pawprint.fill"),
        PuzzleCategory(id: "sea", title: "Under the Sea", symbol: "fish.fill"),
        PuzzleCategory(id: "space", title: "Space", symbol: "moon.stars.fill"),
        PuzzleCategory(id: "food", title: "Yummy", symbol: "birthday.cake.fill"),
        PuzzleCategory(id: "vehicles", title: "Things That Go", symbol: "car.fill"),
        PuzzleCategory(id: "nature", title: "Outdoors", symbol: "leaf.fill"),
        PuzzleCategory(id: "fun", title: "Just for Fun", symbol: "sparkles"),
        PuzzleCategory(id: "christmas", title: "Christmas", symbol: "gift.fill"),
    ]

    /// Easiest first, then by title.
    let puzzles: [Puzzle]
    /// Files that failed validation, with the reason. Empty in a healthy build.
    let problems: [String]

    @ObservationIgnored private let byID: [String: Puzzle]

    init(bundle: Bundle = .main) {
        var loaded: [Puzzle] = []
        var problems: [String] = []

        let urls = (bundle.urls(forResourcesWithExtension: "json", subdirectory: nil) ?? [])
            .filter { $0.lastPathComponent.hasPrefix(Self.filePrefix) }
            .sorted { $0.lastPathComponent < $1.lastPathComponent }

        for url in urls {
            do {
                let file = try PuzzleFile.decode(Data(contentsOf: url))
                loaded.append(try file.makePuzzle())
            } catch {
                problems.append("\(url.lastPathComponent): \(error)")
            }
        }

        var byID: [String: Puzzle] = [:]
        for puzzle in loaded {
            if byID[puzzle.id] != nil {
                problems.append("Duplicate picture id \(puzzle.id)")
            }
            byID[puzzle.id] = puzzle
        }

        self.puzzles = byID.values.sorted {
            ($0.difficulty.rawValue, $0.cells.count, $0.title) < ($1.difficulty.rawValue, $1.cells.count, $1.title)
        }
        self.problems = problems
        self.byID = byID
        assert(problems.isEmpty, "Bundled pictures failed to load:\n" + problems.joined(separator: "\n"))
    }

    func puzzles(in category: PuzzleCategory) -> [Puzzle] {
        puzzles.filter { $0.category == category.id }
    }

    func puzzle(withID id: String) -> Puzzle? {
        byID[id]
    }
}
