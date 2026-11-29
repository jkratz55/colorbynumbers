import SwiftData
import SwiftUI

/// The screen where a picture is colored: the board fills it edge to edge, with the
/// controls floating on top.
struct ColoringView: View {
    let puzzle: Puzzle
    let onClose: () -> Void

    @Environment(\.modelContext) private var modelContext
    @Environment(\.scenePhase) private var scenePhase
    @Environment(SoundPlayer.self) private var sounds

    @State private var model: ColoringModel?
    @State private var topBarHeight: CGFloat = 0
    @State private var paletteHeight: CGFloat = 0

    var body: some View {
        GeometryReader { geometry in
            ZStack {
                Theme.boardBackground
                    .ignoresSafeArea()

                if let model {
                    content(model, safeArea: geometry.safeAreaInsets)
                }
            }
        }
        .onAppear {
            if model == nil {
                model = ColoringModel(puzzle: puzzle, context: modelContext, sounds: sounds)
            }
        }
        .onDisappear {
            model?.saveNow()
        }
        .onChange(of: scenePhase) { _, phase in
            if phase != .active {
                model?.saveNow()
            }
        }
        .statusBarHidden()
        .persistentSystemOverlays(.hidden)
        .defersSystemGestures(on: .all)
    }

    @ViewBuilder
    private func content(_ model: ColoringModel, safeArea: EdgeInsets) -> some View {
        let session = model.session

        BoardCanvas(
            session: session,
            selectedNumber: session.selectedNumber,
            obscuredInsets: EdgeInsets(
                top: safeArea.top + topBarHeight + 12,
                leading: safeArea.leading + 12,
                bottom: safeArea.bottom + (model.isShowingCompletion ? 0 : paletteHeight) + 12,
                trailing: safeArea.trailing + 12
            ),
            proxy: model.board,
            onFill: model.handleFill,
            onWrongNumberTap: model.handleWrongNumberTap,
            onStrokeEnded: model.handleStrokeEnded
        )
        .id(model.boardGeneration)
        .ignoresSafeArea()
        .allowsHitTesting(!model.isShowingCompletion)

        VStack(spacing: 0) {
            topBar(model)
                .onGeometryChange(for: CGFloat.self) { $0.size.height } action: { topBarHeight = $0 }

            Spacer(minLength: 0)

            if !model.isShowingCompletion {
                PaletteBar(
                    session: session,
                    nudgedNumber: model.nudgedNumber,
                    nudgeCount: model.nudgeCount,
                    onSelect: model.select
                )
                .padding(.horizontal, 16)
                .padding(.bottom, 8)
                .onGeometryChange(for: CGFloat.self) { $0.size.height } action: { paletteHeight = $0 }
                .transition(.move(edge: .bottom).combined(with: .opacity))
            }
        }
        .animation(.smooth(duration: 0.4), value: model.isShowingCompletion)

        if model.isShowingCompletion {
            CompletionView(
                puzzle: puzzle,
                fillOrder: model.fillOrder,
                onStartOver: model.startOver,
                onClose: close
            )
            .transition(.opacity)
        }
    }

    private func topBar(_ model: ColoringModel) -> some View {
        HStack(spacing: 12) {
            RoundGlassButton(symbol: "house.fill", label: "Back to pictures", action: close)

            Spacer(minLength: 0)

            if !model.isShowingCompletion {
                ProgressPill(progress: model.session.progress)

                Spacer(minLength: 0)

                RoundGlassButton(symbol: "lightbulb.fill", label: "Show me where", tint: Theme.sun, action: model.showHint)
                RoundGlassButton(
                    symbol: "arrow.up.left.and.arrow.down.right",
                    label: "See the whole picture",
                    action: model.board.zoomToFit
                )
            }
        }
        .padding(.horizontal, 16)
        .padding(.top, 8)
        .padding(.bottom, 4)
    }

    private func close() {
        model?.saveNow()
        onClose()
    }
}

/// How much of the picture is done, as a bar that fills toward a star.
struct ProgressPill: View {
    let progress: Double

    var body: some View {
        HStack(spacing: 10) {
            GeometryReader { geometry in
                ZStack(alignment: .leading) {
                    Capsule()
                        .fill(Theme.ink.opacity(0.12))
                    Capsule()
                        .fill(Theme.leaf)
                        .frame(width: max(geometry.size.height, geometry.size.width * progress))
                        .opacity(progress > 0 ? 1 : 0)
                }
            }
            .frame(width: 150, height: 14)

            Image(systemName: progress >= 1 ? "star.fill" : "star")
                .font(.system(size: 20, weight: .bold))
                .foregroundStyle(progress >= 1 ? Theme.sun : Theme.softInk)
        }
        .padding(.horizontal, 18)
        .frame(height: 60)
        .glassEffect(.regular, in: .capsule)
        .animation(.smooth(duration: 0.3), value: progress)
        .accessibilityElement()
        .accessibilityLabel("Progress")
        .accessibilityValue("\(Int(progress * 100)) percent")
    }
}
