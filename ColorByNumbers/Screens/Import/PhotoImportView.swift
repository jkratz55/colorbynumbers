import PhotosUI
import SwiftData
import SwiftUI

/// "Make your own": pick a photo, choose how tricky it should be, and get a new
/// picture to color.
struct PhotoImportView: View {
    /// Called with the new picture once it has been saved.
    let onCreated: (Puzzle) -> Void

    /// How big and how colorful the new picture is.
    enum Level: Int, CaseIterable, Identifiable {
        case easy, medium, hard, expert

        var id: Int { rawValue }

        var title: String {
            switch self {
            case .easy: "Easy"
            case .medium: "Medium"
            case .hard: "Hard"
            case .expert: "Super"
            }
        }

        var options: ImageQuantizer.Options {
            switch self {
            case .easy: .easy
            case .medium: .medium
            case .hard: .hard
            case .expert: .expert
            }
        }
    }

    private struct Request: Equatable {
        var photo: Int
        var level: Level
    }

    @Environment(\.dismiss) private var dismiss
    @Environment(\.modelContext) private var modelContext
    @Query private var existing: [CustomPuzzle]

    @State private var selection: PhotosPickerItem?
    @State private var photoData: Data?
    @State private var photoNumber = 0
    @State private var level: Level = .medium
    @State private var result: ImageQuantizer.Result?
    @State private var preview: CGImage?
    @State private var isWorking = false
    @State private var didFail = false

    var body: some View {
        ZStack {
            Theme.galleryBackground
                .ignoresSafeArea()

            VStack(spacing: 24) {
                header

                if photoData == nil && !isWorking {
                    chooser
                } else {
                    editor
                }
            }
            .padding(28)
        }
        .onChange(of: selection) { _, item in
            guard let item else { return }
            load(item)
        }
        .task(id: Request(photo: photoNumber, level: level)) {
            await convert()
        }
    }

    // MARK: Pieces

    private var header: some View {
        HStack(spacing: 16) {
            RoundGlassButton(symbol: "xmark", label: "Close") {
                dismiss()
            }
            Text("Make your own")
                .font(Theme.title(38))
                .foregroundStyle(Theme.ink)
            Spacer(minLength: 0)
        }
    }

    /// The first step: nothing chosen yet.
    private var chooser: some View {
        VStack(spacing: 28) {
            Spacer(minLength: 0)

            Image(systemName: "photo.on.rectangle.angled")
                .font(.system(size: 110, weight: .bold))
                .foregroundStyle(Theme.coral)

            Text(didFail ? "That photo didn't work. Try another one." : "Turn a photo into a picture to color.")
                .font(Theme.label(24))
                .foregroundStyle(Theme.softInk)
                .multilineTextAlignment(.center)

            PhotosPicker(selection: $selection, matching: .images) {
                PillLabel(title: "Choose a photo", symbol: "photo.fill", isProminent: true)
            }
            .buttonStyle(.plain)
            .glassEffect(.regular.tint(Theme.sky).interactive(), in: .capsule)

            Spacer(minLength: 0)
        }
        .frame(maxWidth: .infinity)
    }

    /// The second step: preview, difficulty and go.
    private var editor: some View {
        VStack(spacing: 24) {
            ZStack {
                if let preview {
                    Image(decorative: preview, scale: 1)
                        .interpolation(.none)
                        .resizable()
                        .aspectRatio(1, contentMode: .fit)
                        .opacity(isWorking ? 0.4 : 1)
                } else {
                    Color.clear
                        .aspectRatio(1, contentMode: .fit)
                }
                if isWorking {
                    ProgressView()
                        .controlSize(.extraLarge)
                }
            }
            .padding(18)
            .background(.white, in: .rect(cornerRadius: 34, style: .continuous))
            .shadow(color: Theme.ink.opacity(0.16), radius: 20, y: 10)
            .frame(maxWidth: 560, maxHeight: .infinity)
            .animation(.smooth(duration: 0.2), value: isWorking)

            HStack(spacing: 12) {
                ForEach(Level.allCases) { candidate in
                    LevelButton(level: candidate, isSelected: candidate == level) {
                        level = candidate
                    }
                }
            }

            HStack(spacing: 16) {
                PhotosPicker(selection: $selection, matching: .images) {
                    PillLabel(title: "Another photo", symbol: "photo.fill")
                }
                .buttonStyle(.plain)
                .glassEffect(.regular.interactive(), in: .capsule)

                PillButton(title: "Color it!", symbol: "paintbrush.pointed.fill", isProminent: true, action: save)
                    .disabled(result == nil || isWorking)
                    .opacity(result == nil || isWorking ? 0.5 : 1)
            }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
    }

    // MARK: Work

    private func load(_ item: PhotosPickerItem) {
        isWorking = true
        didFail = false
        Task {
            if let data = try? await item.loadTransferable(type: Data.self) {
                photoData = data
                photoNumber += 1
            } else {
                isWorking = false
                didFail = photoData == nil
            }
        }
    }

    private func convert() async {
        guard let photoData else { return }
        isWorking = true
        defer { isWorking = false }

        do {
            let converted = try await ImageQuantizer.makePicture(from: photoData, options: level.options)
            guard !Task.isCancelled else { return }
            result = converted
            preview = makePuzzle(from: converted, id: "preview", title: "").flatMap {
                PuzzleRenderer.image(for: $0, filled: nil)
            }
        } catch {
            guard !Task.isCancelled else { return }
            self.photoData = nil
            result = nil
            preview = nil
            didFail = true
        }
    }

    private func makePuzzle(from result: ImageQuantizer.Result, id: String, title: String) -> Puzzle? {
        guard !result.palette.isEmpty, result.cells.count == result.width * result.height else { return nil }
        return Puzzle(
            id: id,
            title: title,
            category: CustomPuzzle.category,
            width: result.width,
            height: result.height,
            palette: result.palette,
            cells: result.cells
        )
    }

    private func save() {
        guard let result, !result.palette.isEmpty else { return }
        let custom = CustomPuzzle(
            title: "My Picture \(existing.count + 1)",
            width: result.width,
            height: result.height,
            palette: result.palette,
            cells: result.cells
        )
        modelContext.insert(custom)
        try? modelContext.save()
        if let puzzle = custom.puzzle {
            onCreated(puzzle)
        } else {
            dismiss()
        }
    }
}

private struct LevelButton: View {
    let level: PhotoImportView.Level
    let isSelected: Bool
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            VStack(spacing: 6) {
                HStack(spacing: 4) {
                    ForEach(0...level.rawValue, id: \.self) { _ in
                        Image(systemName: "square.grid.3x3.fill")
                            .font(.system(size: 13, weight: .bold))
                    }
                }
                Text(level.title)
                    .font(Theme.label(18))
            }
            .foregroundStyle(isSelected ? .white : Theme.ink)
            .frame(width: 112, height: 68)
            .contentShape(.rect(cornerRadius: 22))
        }
        .buttonStyle(.plain)
        .glassEffect(isSelected ? .regular.tint(Theme.grape).interactive() : .regular.interactive(), in: .rect(cornerRadius: 22))
        .accessibilityAddTraits(isSelected ? .isSelected : [])
    }
}
