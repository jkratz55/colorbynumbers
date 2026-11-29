import SwiftUI

/// Lets SwiftUI controls ask the board to do something.
final class BoardProxy {
    fileprivate(set) weak var view: BoardView?

    func zoomToFit() {
        view?.zoomToFit(animated: true)
    }

    func showHint(cell: Int) {
        view?.showHint(cell: cell)
    }

    var centerCell: (column: Int, row: Int)? {
        view?.centerCell
    }
}

/// The board, hosted in SwiftUI.
///
/// Painting goes straight from the board to the session and back, so SwiftUI is not
/// involved in filling cells; it only passes down the selected color and the insets.
struct BoardCanvas: UIViewRepresentable {
    let session: ColoringSession
    let selectedNumber: Int
    let obscuredInsets: EdgeInsets
    let proxy: BoardProxy
    var onFill: (ColoringSession.FillResult) -> Void = { _ in }
    var onWrongNumberTap: (Int) -> Void = { _ in }
    var onStrokeEnded: () -> Void = {}

    func makeCoordinator() -> Coordinator {
        Coordinator(parent: self)
    }

    func makeUIView(context: Context) -> BoardView {
        let view = BoardView()
        let coordinator = context.coordinator
        view.paintHandler = { [weak coordinator] candidates in
            coordinator?.paint(candidates) ?? []
        }
        view.wrongNumberTapHandler = { [weak coordinator] number in
            coordinator?.parent.onWrongNumberTap(number)
        }
        view.strokeEndedHandler = { [weak coordinator] in
            coordinator?.parent.onStrokeEnded()
        }
        view.obscuredInsets = uiInsets
        view.configure(puzzle: session.puzzle, filled: session.filled, selectedNumber: selectedNumber)
        proxy.view = view
        return view
    }

    func updateUIView(_ view: BoardView, context: Context) {
        context.coordinator.parent = self
        proxy.view = view
        view.obscuredInsets = uiInsets
        view.setSelectedNumber(selectedNumber)
    }

    private var uiInsets: UIEdgeInsets {
        UIEdgeInsets(
            top: obscuredInsets.top,
            left: obscuredInsets.leading,
            bottom: obscuredInsets.bottom,
            right: obscuredInsets.trailing
        )
    }

    final class Coordinator {
        var parent: BoardCanvas

        init(parent: BoardCanvas) {
            self.parent = parent
        }

        func paint(_ candidates: [Int]) -> [Int] {
            let result = parent.session.fill(candidates)
            if !result.cells.isEmpty {
                parent.onFill(result)
            }
            return result.cells
        }
    }
}
