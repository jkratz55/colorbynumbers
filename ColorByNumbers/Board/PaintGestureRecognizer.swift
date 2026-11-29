import UIKit
import UIKit.UIGestureRecognizerSubclass

/// One-finger painting that lives alongside a scroll view's two-finger pan and pinch.
///
/// A touch is held back for a moment before it becomes a stroke, so that when a
/// second finger follows quickly the pair is treated as a pinch rather than as paint.
/// Once a stroke is properly under way, extra fingers are ignored and the board
/// refuses to zoom or scroll until the finger lifts.
///
/// The recognizer never prevents, and is never prevented by, other recognizers; the
/// board decides who wins. Strokes are reported through closures rather than
/// target-action because they start from a timer as well as from touch events.
final class PaintGestureRecognizer: UIGestureRecognizer {
    /// How long a still finger waits before it starts painting.
    static let holdDelay: TimeInterval = 0.06
    /// Movement that starts a stroke straight away, without waiting out the delay.
    static let startSlop: CGFloat = 4
    /// Up to this much movement a stroke still counts as a tap, and can still give
    /// way to a pinch.
    static let committedTravel: CGFloat = 10

    /// The view whose coordinate space stroke points are reported in.
    weak var coordinateView: UIView?

    var onBegan: ((CGPoint) -> Void)?
    var onMoved: (([CGPoint]) -> Void)?
    /// Called when a stroke finishes for any reason. `wasTap` is true when the
    /// finger lifted without really moving.
    var onEnded: ((_ wasTap: Bool) -> Void)?

    private(set) var isStroking = false
    /// How far the finger has moved on screen since it landed.
    private(set) var travel: CGFloat = 0

    /// True once the stroke has moved far enough that it should not be interrupted.
    var isCommitted: Bool {
        isStroking && travel > Self.committedTravel
    }

    private var trackedTouch: UITouch?
    private var startInWindow: CGPoint = .zero
    private var startInCoordinateView: CGPoint = .zero

    override init(target: Any?, action: Selector?) {
        super.init(target: target, action: action)
        cancelsTouchesInView = false
        delaysTouchesBegan = false
        delaysTouchesEnded = false
    }

    // MARK: Arbitration

    override func canPrevent(_ preventedGestureRecognizer: UIGestureRecognizer) -> Bool {
        false
    }

    override func canBePrevented(by preventingGestureRecognizer: UIGestureRecognizer) -> Bool {
        false
    }

    /// Gives up the current touch so another gesture can have it. Anything already
    /// painted stays painted.
    func cancelStroke() {
        guard trackedTouch != nil else { return }
        cancelHoldTimer()
        if isStroking {
            finishStroke(wasTap: false)
            state = .cancelled
        } else {
            state = .failed
        }
        trackedTouch = nil
    }

    // MARK: Touches

    override func touchesBegan(_ touches: Set<UITouch>, with event: UIEvent) {
        if let trackedTouch {
            if isCommitted {
                // A stray finger or palm during a stroke is not ours to handle.
                for touch in touches where touch !== trackedTouch {
                    ignore(touch, for: event)
                }
            } else {
                // A second finger before the stroke got going: this is a pinch.
                cancelStroke()
            }
            return
        }

        guard state == .possible, touches.count == 1, (event.touches(for: self)?.count ?? 1) == 1,
              let touch = touches.first
        else {
            state = .failed
            return
        }

        trackedTouch = touch
        travel = 0
        startInWindow = touch.location(in: nil)
        startInCoordinateView = touch.location(in: coordinateView)
        perform(#selector(holdDelayElapsed), with: nil, afterDelay: Self.holdDelay)
    }

    override func touchesMoved(_ touches: Set<UITouch>, with event: UIEvent) {
        guard let trackedTouch, touches.contains(trackedTouch) else { return }

        let location = trackedTouch.location(in: nil)
        travel = max(travel, hypot(location.x - startInWindow.x, location.y - startInWindow.y))

        if !isStroking {
            guard travel >= Self.startSlop else { return }
            beginStroke()
        }

        let samples = event.coalescedTouches(for: trackedTouch) ?? [trackedTouch]
        onMoved?(samples.map { $0.location(in: coordinateView) })
        state = .changed
    }

    override func touchesEnded(_ touches: Set<UITouch>, with event: UIEvent) {
        guard let trackedTouch, touches.contains(trackedTouch) else { return }

        if !isStroking {
            // A quick tap: paint where the finger landed.
            beginStroke()
        }
        finishStroke(wasTap: travel <= Self.committedTravel)
        state = .ended
        self.trackedTouch = nil
    }

    override func touchesCancelled(_ touches: Set<UITouch>, with event: UIEvent) {
        guard let trackedTouch, touches.contains(trackedTouch) else { return }
        cancelStroke()
    }

    override func reset() {
        super.reset()
        cancelHoldTimer()
        if isStroking {
            finishStroke(wasTap: false)
        }
        trackedTouch = nil
        travel = 0
    }

    // MARK: Stroke lifecycle

    @objc private func holdDelayElapsed() {
        guard trackedTouch != nil, !isStroking else { return }
        beginStroke()
    }

    private func beginStroke() {
        cancelHoldTimer()
        isStroking = true
        state = .began
        onBegan?(startInCoordinateView)
    }

    private func finishStroke(wasTap: Bool) {
        cancelHoldTimer()
        guard isStroking else { return }
        isStroking = false
        onEnded?(wasTap)
    }

    private func cancelHoldTimer() {
        NSObject.cancelPreviousPerformRequests(withTarget: self, selector: #selector(holdDelayElapsed), object: nil)
    }
}
