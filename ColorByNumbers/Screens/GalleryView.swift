import SwiftData
import SwiftUI

/// Home: every picture, grouped into shelves.
struct GalleryView: View {
    let onOpen: (Puzzle) -> Void

    @Environment(PuzzleLibrary.self) private var library
    @Environment(\.modelContext) private var modelContext

    @Query private var progressRecords: [PuzzleProgress]
    @Query(sort: \CustomPuzzle.createdAt, order: .reverse) private var customPuzzles: [CustomPuzzle]

    @State private var isShowingSettings = false
    @State private var isMakingPicture = false

    private let columns = [GridItem(.adaptive(minimum: 150, maximum: 210), spacing: 22, alignment: .top)]

    var body: some View {
        let progress = progressByPuzzle

        ScrollView {
            LazyVStack(alignment: .leading, spacing: 36) {
                header

                Shelf(title: "My Pictures", symbol: "photo.fill", tint: Theme.coral) {
                    LazyVGrid(columns: columns, alignment: .leading, spacing: 24) {
                        MakeYourOwnCard {
                            isMakingPicture = true
                        }
                        ForEach(customPuzzles) { custom in
                            if let puzzle = custom.puzzle {
                                card(for: puzzle, progress: progress[puzzle.id])
                                    .contextMenu {
                                        startOverButton(for: progress[puzzle.id])
                                        Button("Delete picture", systemImage: "trash", role: .destructive) {
                                            delete(custom, progress: progress[puzzle.id])
                                        }
                                    }
                            }
                        }
                    }
                }

                ForEach(Array(PuzzleLibrary.categories.enumerated()), id: \.element.id) { index, category in
                    let puzzles = library.puzzles(in: category)
                    if !puzzles.isEmpty {
                        Shelf(title: category.title, symbol: category.symbol, tint: Self.shelfTints[index % Self.shelfTints.count]) {
                            LazyVGrid(columns: columns, alignment: .leading, spacing: 24) {
                                ForEach(puzzles) { puzzle in
                                    card(for: puzzle, progress: progress[puzzle.id])
                                        .contextMenu {
                                            startOverButton(for: progress[puzzle.id])
                                        }
                                }
                            }
                        }
                    }
                }
            }
            .padding(.horizontal, 30)
            .padding(.top, 20)
            .padding(.bottom, 40)
        }
        .background {
            Theme.galleryBackground.ignoresSafeArea()
        }
        .sheet(isPresented: $isShowingSettings) {
            SettingsView()
        }
        .fullScreenCover(isPresented: $isMakingPicture) {
            PhotoImportView { puzzle in
                isMakingPicture = false
                onOpen(puzzle)
            }
        }
    }

    private static let shelfTints: [Color] = [Theme.sky, Theme.leaf, Theme.grape, Theme.sun, Theme.coral]

    private var header: some View {
        HStack(alignment: .center, spacing: 16) {
            Image(systemName: "paintpalette.fill")
                .font(.system(size: 44))
                .symbolRenderingMode(.multicolor)

            Text("Color by Numbers")
                .font(Theme.title(44))
                .foregroundStyle(Theme.ink)
                .minimumScaleFactor(0.6)
                .lineLimit(1)

            Spacer(minLength: 0)

            RoundGlassButton(symbol: "gearshape.fill", label: "Settings", tint: Theme.softInk) {
                isShowingSettings = true
            }
        }
    }

    private func card(for puzzle: Puzzle, progress: PuzzleProgress?) -> some View {
        PuzzleCard(puzzle: puzzle, progress: progress) {
            onOpen(puzzle)
        }
    }

    @ViewBuilder
    private func startOverButton(for progress: PuzzleProgress?) -> some View {
        if let progress, progress.isStarted {
            Button("Start over", systemImage: "arrow.counterclockwise") {
                modelContext.delete(progress)
                try? modelContext.save()
            }
        }
    }

    /// The most recent progress for each picture.
    private var progressByPuzzle: [String: PuzzleProgress] {
        Dictionary(progressRecords.map { ($0.puzzleID, $0) }) { first, second in
            first.updatedAt >= second.updatedAt ? first : second
        }
    }

    private func delete(_ custom: CustomPuzzle, progress: PuzzleProgress?) {
        if let progress {
            modelContext.delete(progress)
        }
        modelContext.delete(custom)
        try? modelContext.save()
    }
}

/// A titled group of cards.
private struct Shelf<Content: View>: View {
    let title: String
    let symbol: String
    let tint: Color
    @ViewBuilder let content: Content

    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            HStack(spacing: 12) {
                Image(systemName: symbol)
                    .font(.system(size: 20, weight: .bold))
                    .foregroundStyle(.white)
                    .frame(width: 42, height: 42)
                    .background(tint, in: .circle)

                Text(title)
                    .font(Theme.title(28))
                    .foregroundStyle(Theme.ink)
            }
            .accessibilityElement(children: .combine)
            .accessibilityAddTraits(.isHeader)

            content
        }
    }
}

/// One picture in the gallery.
struct PuzzleCard: View {
    let puzzle: Puzzle
    let progress: PuzzleProgress?
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            VStack(spacing: 10) {
                RoundedRectangle(cornerRadius: 28, style: .continuous)
                    .fill(.white)
                    .aspectRatio(1, contentMode: .fit)
                    .shadow(color: Theme.ink.opacity(0.13), radius: 10, y: 5)
                    .overlay {
                        PuzzleThumbnail(puzzle: puzzle, progress: progress)
                            .padding(16)
                    }
                    .overlay(alignment: .topTrailing) {
                        badge
                            .offset(x: 8, y: -8)
                    }

                HStack(spacing: 8) {
                    Text(puzzle.title)
                        .font(Theme.label(17))
                        .foregroundStyle(Theme.ink)
                        .lineLimit(1)

                    DifficultyDots(difficulty: puzzle.difficulty)
                }
            }
        }
        .buttonStyle(CardButtonStyle())
        .accessibilityLabel(accessibilityText)
    }

    @ViewBuilder
    private var badge: some View {
        if let progress, progress.isComplete {
            Image(systemName: "star.fill")
                .font(.system(size: 20, weight: .bold))
                .foregroundStyle(.white)
                .frame(width: 40, height: 40)
                .background(Theme.sun, in: .circle)
                .overlay { Circle().strokeBorder(.white, lineWidth: 3) }
                .shadow(color: Theme.ink.opacity(0.2), radius: 4, y: 2)
        } else if let progress, progress.isStarted {
            ZStack {
                Circle()
                    .fill(.white)
                Circle()
                    .inset(by: 6)
                    .stroke(Theme.ink.opacity(0.12), lineWidth: 6)
                Circle()
                    .inset(by: 6)
                    .trim(from: 0, to: progress.fraction)
                    .stroke(Theme.leaf, style: StrokeStyle(lineWidth: 6, lineCap: .round))
                    .rotationEffect(.degrees(-90))
            }
            .frame(width: 40, height: 40)
            .shadow(color: Theme.ink.opacity(0.2), radius: 4, y: 2)
        }
    }

    private var accessibilityText: String {
        if let progress, progress.isComplete {
            "\(puzzle.title), finished"
        } else if let progress, progress.isStarted {
            "\(puzzle.title), \(Int(progress.fraction * 100)) percent done"
        } else {
            puzzle.title
        }
    }
}

/// The tile that starts "make a picture from a photo".
private struct MakeYourOwnCard: View {
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            VStack(spacing: 10) {
                RoundedRectangle(cornerRadius: 28, style: .continuous)
                    .fill(.white.opacity(0.6))
                    .aspectRatio(1, contentMode: .fit)
                    .overlay {
                        RoundedRectangle(cornerRadius: 28, style: .continuous)
                            .strokeBorder(Theme.coral.opacity(0.7), style: StrokeStyle(lineWidth: 3, dash: [9, 8]))
                    }
                    .overlay {
                        VStack(spacing: 10) {
                            Image(systemName: "camera.fill")
                                .font(.system(size: 44, weight: .bold))
                            Image(systemName: "plus")
                                .font(.system(size: 24, weight: .heavy))
                        }
                        .foregroundStyle(Theme.coral)
                    }

                Text("Make your own")
                    .font(Theme.label(17))
                    .foregroundStyle(Theme.ink)
                    .lineLimit(1)
            }
        }
        .buttonStyle(CardButtonStyle())
    }
}

/// One to three dots: how big a job the picture is.
struct DifficultyDots: View {
    let difficulty: Difficulty

    var body: some View {
        HStack(spacing: 3) {
            ForEach(0..<3, id: \.self) { index in
                Circle()
                    .fill(index <= difficulty.rawValue ? color : Theme.ink.opacity(0.12))
                    .frame(width: 7, height: 7)
            }
        }
        .accessibilityHidden(true)
    }

    private var color: Color {
        switch difficulty {
        case .easy: Theme.leaf
        case .medium: Theme.sun
        case .hard: Theme.coral
        }
    }
}

/// Cards dip slightly when pressed.
struct CardButtonStyle: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .scaleEffect(configuration.isPressed ? 0.94 : 1)
            .animation(.snappy(duration: 0.18), value: configuration.isPressed)
    }
}

/// The picture as it currently stands: untouched pictures show the finished art so
/// children can choose by what they like; started ones show how far they have got.
struct PuzzleThumbnail: View {
    let puzzle: Puzzle
    let progress: PuzzleProgress?

    var body: some View {
        if let image = ThumbnailCache.shared.image(for: puzzle, progress: progress) {
            Image(decorative: image, scale: 1)
                .interpolation(.none)
                .resizable()
                .aspectRatio(CGFloat(puzzle.width) / CGFloat(puzzle.height), contentMode: .fit)
        }
    }
}

/// Thumbnails are tiny bitmaps, but the gallery asks for them on every redraw.
final class ThumbnailCache {
    static let shared = ThumbnailCache()

    private let cache = NSCache<NSString, CGImage>()

    func image(for puzzle: Puzzle, progress: PuzzleProgress?) -> CGImage? {
        let partial = progress.flatMap { $0.isStarted && !$0.isComplete ? $0 : nil }
        let key = "\(puzzle.id)#\(partial?.filledCount ?? -1)" as NSString
        if let cached = cache.object(forKey: key) {
            return cached
        }

        let filled = partial.map {
            FillOrderCodec.filledMask(for: puzzle, order: FillOrderCodec.decode($0.fillOrder))
        }
        guard let image = PuzzleRenderer.image(for: puzzle, filled: filled) else { return nil }
        cache.setObject(image, forKey: key)
        return image
    }
}
