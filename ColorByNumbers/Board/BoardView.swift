import UIKit

/// The zoomable picture.
///
/// A scroll view zooms a stack of layers, so the system animates panning, pinching
/// and bouncing without any per-frame work here:
///
/// 1. paper: a white sheet with a soft shadow;
/// 2. bitmap: one pixel per cell, scaled up without smoothing;
/// 3. grid: hairlines between cells;
/// 4. numbers: one small layer per unfilled cell, sharing a few glyph images that
///    are drawn large and only ever scaled down, so they stay sharp;
/// 5. effects: the hint ring and the flash when a cell fills.
final class BoardView: UIScrollView, UIScrollViewDelegate {
    // MARK: Tuning

    /// Size of one cell in content points at zoom 1.
    static let cellSize: CGFloat = 64
    /// White border around the grid, in content points.
    static let margin: CGFloat = 28
    /// Finger brush radius in screen points.
    static let brushRadius: CGFloat = 18
    /// The most a cell is normally magnified.
    private static let standardMaxZoom: CGFloat = 1.25
    /// On-screen cell sizes between which numbers and grid lines fade in.
    private static let numberFade: ClosedRange<CGFloat> = 12...17
    private static let gridFade: ClosedRange<CGFloat> = 5...9
    /// On-screen cell size the hint zooms in to.
    private static let hintCellSize: CGFloat = 44
    private static let glyphPixels: CGFloat = 256
    private static let maxFlashesPerPaint = 24

    // MARK: Hooks

    /// Offered the cells under the brush; returns the ones that were actually filled.
    var paintHandler: (([Int]) -> [Int])?
    /// A tap landed on an unfilled cell that carries a different number.
    var wrongNumberTapHandler: ((Int) -> Void)?
    var strokeEndedHandler: (() -> Void)?

    /// Screen edges covered by floating controls. The picture is fitted and centred
    /// inside what is left, but can still scroll underneath them.
    var obscuredInsets: UIEdgeInsets = .zero {
        didSet {
            guard obscuredInsets != oldValue else { return }
            needsLimitUpdate = true
            setNeedsLayout()
        }
    }

    // MARK: State

    private var puzzle: Puzzle?
    private var filled: [Bool] = []
    private var selectedNumber = 0
    private var pixels: [UInt8] = []

    private let contentView = UIView()
    private let paperLayer = CALayer()
    private let bitmapLayer = CALayer()
    private let gridContainer = CALayer()
    private let numbersContainer = CALayer()
    private let effectsContainer = CALayer()
    private var verticalLines: [CALayer] = []
    private var horizontalLines: [CALayer] = []
    private var numberLayers: [CALayer?] = []

    private let paintRecognizer = PaintGestureRecognizer()
    private var lastStrokePoint: CGPoint?
    private var strokeFilledSomething = false

    private var baseSize: CGSize = .zero
    private var laidOutSize: CGSize = .zero
    private var needsLimitUpdate = true
    private var isFitted = true

    private static var glyphCache: [Int: CGImage] = [:]

    // MARK: Setup

    override init(frame: CGRect) {
        super.init(frame: frame)

        delegate = self
        backgroundColor = .clear
        showsVerticalScrollIndicator = false
        showsHorizontalScrollIndicator = false
        contentInsetAdjustmentBehavior = .never
        alwaysBounceVertical = true
        alwaysBounceHorizontal = true
        bouncesZoom = true
        delaysContentTouches = false
        scrollsToTop = false
        panGestureRecognizer.minimumNumberOfTouches = 2

        contentView.isUserInteractionEnabled = false
        addSubview(contentView)

        paperLayer.backgroundColor = UIColor.white.cgColor
        paperLayer.cornerRadius = Self.margin
        paperLayer.cornerCurve = .continuous
        paperLayer.shadowColor = UIColor.black.cgColor
        paperLayer.shadowOpacity = 0.16
        paperLayer.shadowRadius = 36
        paperLayer.shadowOffset = CGSize(width: 0, height: 14)

        bitmapLayer.magnificationFilter = .nearest
        bitmapLayer.minificationFilter = .nearest
        bitmapLayer.contentsGravity = .resize

        for layer in [paperLayer, bitmapLayer, gridContainer, numbersContainer, effectsContainer] {
            contentView.layer.addSublayer(layer)
        }

        paintRecognizer.coordinateView = contentView
        paintRecognizer.onBegan = { [weak self] point in self?.strokeBegan(at: point) }
        paintRecognizer.onMoved = { [weak self] points in self?.strokeMoved(through: points) }
        paintRecognizer.onEnded = { [weak self] wasTap in self?.strokeEnded(wasTap: wasTap) }
        addGestureRecognizer(paintRecognizer)
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("init(coder:) is not supported")
    }

    /// Shows a picture. `filled` says which cells already have their color.
    func configure(puzzle: Puzzle, filled: [Bool], selectedNumber: Int) {
        precondition(filled.count == puzzle.cells.count)
        self.puzzle = puzzle
        self.filled = filled
        self.selectedNumber = selectedNumber
        rebuildLayers()
        isFitted = true
        needsLimitUpdate = true
        setNeedsLayout()
    }

    // MARK: Building layers

    private func rebuildLayers() {
        guard let puzzle else { return }

        minimumZoomScale = 1
        maximumZoomScale = 1
        zoomScale = 1

        CATransaction.begin()
        CATransaction.setDisableActions(true)
        defer { CATransaction.commit() }

        let cell = Self.cellSize
        let gridSize = CGSize(width: CGFloat(puzzle.width) * cell, height: CGFloat(puzzle.height) * cell)
        baseSize = CGSize(width: gridSize.width + Self.margin * 2, height: gridSize.height + Self.margin * 2)
        contentView.frame = CGRect(origin: .zero, size: baseSize)
        contentSize = baseSize

        paperLayer.frame = contentView.bounds
        paperLayer.shadowPath = UIBezierPath(roundedRect: paperLayer.bounds, cornerRadius: Self.margin).cgPath

        let gridFrame = CGRect(origin: CGPoint(x: Self.margin, y: Self.margin), size: gridSize)
        for layer in [bitmapLayer, gridContainer, numbersContainer, effectsContainer] {
            layer.frame = gridFrame
        }

        let lineColor = UIColor(white: 0, alpha: 0.2).cgColor
        func makeLine() -> CALayer {
            let line = CALayer()
            line.backgroundColor = lineColor
            return line
        }
        verticalLines = (0...puzzle.width).map { _ in makeLine() }
        horizontalLines = (0...puzzle.height).map { _ in makeLine() }
        gridContainer.sublayers = verticalLines + horizontalLines

        let glyphs = (0...puzzle.palette.count).map { $0 == 0 ? nil : Self.glyphImage(for: $0) }
        numberLayers = puzzle.cells.indices.map { index in
            let number = Int(puzzle.cells[index])
            guard number != 0, !filled[index] else { return nil }
            let layer = CALayer()
            layer.frame = CGRect(
                x: CGFloat(index % puzzle.width) * cell,
                y: CGFloat(index / puzzle.width) * cell,
                width: cell,
                height: cell
            )
            layer.contents = glyphs[number]
            layer.minificationFilter = .trilinear
            return layer
        }
        numbersContainer.sublayers = numberLayers.compactMap { $0 }
        effectsContainer.sublayers = nil

        pixels = PuzzleRenderer.pixels(for: puzzle, filled: filled, selectedNumber: selectedNumber)
        refreshBitmap()
    }

    private static func glyphImage(for number: Int) -> CGImage? {
        if let cached = glyphCache[number] { return cached }

        let side = glyphPixels
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        format.opaque = false
        format.preferredRange = .standard

        let text = "\(number)" as NSString
        let fontSize = side * (number < 10 ? 0.5 : 0.42)
        let plain = UIFont.systemFont(ofSize: fontSize, weight: .bold)
        let font = plain.fontDescriptor.withDesign(.rounded).map { UIFont(descriptor: $0, size: fontSize) } ?? plain
        let attributes: [NSAttributedString.Key: Any] = [
            .font: font,
            .foregroundColor: UIColor(white: 0.16, alpha: 1),
        ]
        let size = text.size(withAttributes: attributes)

        let image = UIGraphicsImageRenderer(size: CGSize(width: side, height: side), format: format).image { _ in
            text.draw(
                at: CGPoint(x: (side - size.width) / 2, y: (side - size.height) / 2),
                withAttributes: attributes
            )
        }.cgImage
        glyphCache[number] = image
        return image
    }

    private func refreshBitmap() {
        guard let puzzle else { return }
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        bitmapLayer.contents = PuzzleRenderer.makeImage(width: puzzle.width, height: puzzle.height, pixels: pixels)
        CATransaction.commit()
    }

    // MARK: Updates from the game

    func setSelectedNumber(_ number: Int) {
        guard number != selectedNumber, let puzzle else { return }
        selectedNumber = number
        pixels = PuzzleRenderer.pixels(for: puzzle, filled: filled, selectedNumber: number)
        refreshBitmap()
    }

    private func applyFills(_ cells: [Int]) {
        guard let puzzle, !cells.isEmpty else { return }

        CATransaction.begin()
        CATransaction.setDisableActions(true)
        for cell in cells {
            filled[cell] = true
            PuzzleRenderer.write(cell: cell, of: puzzle, isFilled: true, selectedNumber: selectedNumber, into: &pixels)
            numberLayers[cell]?.removeFromSuperlayer()
            numberLayers[cell] = nil
        }
        CATransaction.commit()
        refreshBitmap()

        for cell in cells.prefix(Self.maxFlashesPerPaint) {
            flash(cell: cell)
        }
    }

    // MARK: Layout and zoom

    override func layoutSubviews() {
        super.layoutSubviews()
        guard puzzle != nil, bounds.width > 0, bounds.height > 0 else { return }
        if needsLimitUpdate || bounds.size != laidOutSize {
            laidOutSize = bounds.size
            needsLimitUpdate = false
            updateZoomLimits()
        }
    }

    private var uncoveredSize: CGSize {
        bounds.inset(by: obscuredInsets).size
    }

    private func updateZoomLimits() {
        let visible = uncoveredSize
        guard visible.width > 20, visible.height > 20, baseSize.width > 0 else { return }

        let fit = min(visible.width / baseSize.width, visible.height / baseSize.height)
        let keepFitted = isFitted
        maximumZoomScale = max(Self.standardMaxZoom, fit)
        minimumZoomScale = fit

        if keepFitted || zoomScale < fit {
            zoomScale = fit
            isFitted = true
        }
        centerContent()
        if isFitted {
            contentOffset = CGPoint(x: -contentInset.left, y: -contentInset.top)
        }
        updateDetail(forZoom: zoomScale)
    }

    /// Pads the content so a picture smaller than the free area sits in its middle.
    /// Pass the zoom an animation is heading for to set the padding up in advance,
    /// since the system does not report the steps of an animated zoom.
    private func centerContent(forZoom zoom: CGFloat? = nil) {
        let visible = uncoveredSize
        let size = zoom.map { CGSize(width: baseSize.width * $0, height: baseSize.height * $0) } ?? contentSize
        let extraX = max(0, (visible.width - size.width) / 2)
        let extraY = max(0, (visible.height - size.height) / 2)
        let insets = UIEdgeInsets(
            top: obscuredInsets.top + extraY,
            left: obscuredInsets.left + extraX,
            bottom: obscuredInsets.bottom + extraY,
            right: obscuredInsets.right + extraX
        )
        if contentInset != insets {
            contentInset = insets
        }
    }

    /// Fades numbers and grid lines in and out, and keeps the lines hair-thin on
    /// screen whatever the zoom.
    private func updateDetail(forZoom zoom: CGFloat) {
        guard let puzzle, zoom > 0 else { return }
        let onScreenCell = Self.cellSize * zoom

        func fade(_ range: ClosedRange<CGFloat>) -> Float {
            Float(min(1, max(0, (onScreenCell - range.lowerBound) / (range.upperBound - range.lowerBound))))
        }

        CATransaction.begin()
        CATransaction.setDisableActions(true)
        defer { CATransaction.commit() }

        let numberOpacity = fade(Self.numberFade)
        numbersContainer.opacity = numberOpacity
        numbersContainer.isHidden = numberOpacity == 0

        let gridOpacity = fade(Self.gridFade)
        gridContainer.opacity = gridOpacity
        gridContainer.isHidden = gridOpacity == 0
        guard gridOpacity > 0 else { return }

        let thickness = 1 / (traitCollection.displayScale * zoom)
        let width = CGFloat(puzzle.width) * Self.cellSize
        let height = CGFloat(puzzle.height) * Self.cellSize
        for (column, line) in verticalLines.enumerated() {
            line.frame = CGRect(x: CGFloat(column) * Self.cellSize - thickness / 2, y: 0, width: thickness, height: height)
        }
        for (row, line) in horizontalLines.enumerated() {
            line.frame = CGRect(x: 0, y: CGFloat(row) * Self.cellSize - thickness / 2, width: width, height: thickness)
        }
    }

    func zoomToFit(animated: Bool) {
        isFitted = true
        updateDetail(forZoom: minimumZoomScale)
        centerContent(forZoom: minimumZoomScale)
        setZoomScale(minimumZoomScale, animated: animated)
    }

    /// The cell in the middle of what the child can currently see.
    var centerCell: (column: Int, row: Int)? {
        guard let puzzle, zoomScale > 0 else { return nil }
        let visible = bounds.inset(by: obscuredInsets)
        let point = convert(CGPoint(x: visible.midX, y: visible.midY), to: contentView)
        let column = Int((point.x - Self.margin) / Self.cellSize)
        let row = Int((point.y - Self.margin) / Self.cellSize)
        return (min(max(column, 0), puzzle.width - 1), min(max(row, 0), puzzle.height - 1))
    }

    // MARK: Hint

    /// Travels to a cell and rings it so the child can find it.
    func showHint(cell: Int) {
        guard let puzzle, bounds.width > 0 else { return }
        let cellFrame = CGRect(
            x: CGFloat(cell % puzzle.width) * Self.cellSize,
            y: CGFloat(cell / puzzle.width) * Self.cellSize,
            width: Self.cellSize,
            height: Self.cellSize
        )

        let wanted = Self.hintCellSize / Self.cellSize
        let scale = min(maximumZoomScale, max(zoomScale, max(wanted, minimumZoomScale)))
        let size = CGSize(width: bounds.width / scale, height: bounds.height / scale)
        // Aim for the middle of the uncovered area rather than of the whole view.
        let shiftX = (obscuredInsets.right - obscuredInsets.left) / 2 / scale
        let shiftY = (obscuredInsets.bottom - obscuredInsets.top) / 2 / scale
        let target = CGRect(
            x: Self.margin + cellFrame.midX - size.width / 2 + shiftX,
            y: Self.margin + cellFrame.midY - size.height / 2 + shiftY,
            width: size.width,
            height: size.height
        )

        isFitted = scale <= minimumZoomScale * 1.001
        updateDetail(forZoom: scale)
        centerContent(forZoom: scale)
        zoom(to: target, animated: true)
        ring(cellFrame)
    }

    private func ring(_ cellFrame: CGRect) {
        effectsContainer.sublayers?.filter { $0.name == "hint" }.forEach { $0.removeFromSuperlayer() }

        let ring = CALayer()
        ring.name = "hint"
        ring.frame = cellFrame.insetBy(dx: -10, dy: -10)
        ring.cornerRadius = 18
        ring.borderWidth = 9
        ring.borderColor = UIColor(red: 1, green: 0.76, blue: 0.03, alpha: 1).cgColor
        ring.shadowColor = UIColor.black.cgColor
        ring.shadowOpacity = 0.35
        ring.shadowRadius = 6
        ring.shadowOffset = .zero
        effectsContainer.addSublayer(ring)

        let pulse = CABasicAnimation(keyPath: "transform.scale")
        pulse.fromValue = 2.4
        pulse.toValue = 1
        pulse.duration = 0.55
        pulse.autoreverses = true
        pulse.repeatCount = 3
        pulse.timingFunction = CAMediaTimingFunction(name: .easeInEaseOut)

        let fadeOut = CABasicAnimation(keyPath: "opacity")
        fadeOut.fromValue = 1
        fadeOut.toValue = 0
        fadeOut.beginTime = CACurrentMediaTime() + 3.3
        fadeOut.duration = 0.4
        fadeOut.fillMode = .forwards
        fadeOut.isRemovedOnCompletion = false

        CATransaction.begin()
        CATransaction.setCompletionBlock { [weak ring] in ring?.removeFromSuperlayer() }
        ring.add(pulse, forKey: "pulse")
        ring.add(fadeOut, forKey: "fade")
        CATransaction.commit()
    }

    private func flash(cell: Int) {
        guard let puzzle else { return }
        let flash = CALayer()
        flash.frame = CGRect(
            x: CGFloat(cell % puzzle.width) * Self.cellSize,
            y: CGFloat(cell / puzzle.width) * Self.cellSize,
            width: Self.cellSize,
            height: Self.cellSize
        )
        flash.backgroundColor = UIColor.white.cgColor
        flash.opacity = 0
        effectsContainer.addSublayer(flash)

        let fade = CABasicAnimation(keyPath: "opacity")
        fade.fromValue = 0.75
        fade.toValue = 0
        fade.duration = 0.28
        fade.timingFunction = CAMediaTimingFunction(name: .easeOut)

        CATransaction.begin()
        CATransaction.setCompletionBlock { [weak flash] in flash?.removeFromSuperlayer() }
        flash.add(fade, forKey: "fade")
        CATransaction.commit()
    }

    // MARK: Painting

    private func cellPoint(_ contentPoint: CGPoint) -> CGPoint {
        CGPoint(
            x: (contentPoint.x - Self.margin) / Self.cellSize,
            y: (contentPoint.y - Self.margin) / Self.cellSize
        )
    }

    private func strokeBegan(at point: CGPoint) {
        let start = cellPoint(point)
        lastStrokePoint = start
        strokeFilledSomething = false
        paint(from: start, to: start)
    }

    private func strokeMoved(through points: [CGPoint]) {
        guard var last = lastStrokePoint else { return }
        for point in points {
            let next = cellPoint(point)
            paint(from: last, to: next)
            last = next
        }
        lastStrokePoint = last
    }

    private func strokeEnded(wasTap: Bool) {
        if wasTap, !strokeFilledSomething, let point = lastStrokePoint, let puzzle {
            let column = Int(point.x.rounded(.down))
            let row = Int(point.y.rounded(.down))
            if point.x >= 0, point.y >= 0, column < puzzle.width, row < puzzle.height {
                let cell = puzzle.index(column: column, row: row)
                let number = puzzle.number(at: cell)
                if number != 0, number != selectedNumber, !filled[cell] {
                    wrongNumberTapHandler?(number)
                }
            }
        }
        lastStrokePoint = nil
        strokeEndedHandler?()
    }

    private func paint(from start: CGPoint, to end: CGPoint) {
        guard let puzzle, zoomScale > 0 else { return }
        let radius = Self.brushRadius / (zoomScale * Self.cellSize)
        let candidates = StrokeRasterizer.cells(
            from: start,
            to: end,
            radius: radius,
            columns: puzzle.width,
            rows: puzzle.height
        )
        guard !candidates.isEmpty, let newlyFilled = paintHandler?(candidates), !newlyFilled.isEmpty else { return }
        strokeFilledSomething = true
        applyFills(newlyFilled)
    }

    // MARK: Gesture arbitration

    override func gestureRecognizerShouldBegin(_ gestureRecognizer: UIGestureRecognizer) -> Bool {
        if gestureRecognizer === panGestureRecognizer || gestureRecognizer === pinchGestureRecognizer {
            // A stroke that is well under way keeps the board still; otherwise the
            // touch that looked like paint turns out to be the start of a pinch.
            if paintRecognizer.isCommitted {
                return false
            }
            paintRecognizer.cancelStroke()
        }
        return super.gestureRecognizerShouldBegin(gestureRecognizer)
    }

    // MARK: UIScrollViewDelegate

    func viewForZooming(in scrollView: UIScrollView) -> UIView? {
        contentView
    }

    func scrollViewDidZoom(_ scrollView: UIScrollView) {
        centerContent()
        updateDetail(forZoom: zoomScale)
        if isZooming || isZoomBouncing {
            isFitted = zoomScale <= minimumZoomScale * 1.001
        }
    }

    func scrollViewDidEndZooming(_ scrollView: UIScrollView, with view: UIView?, atScale scale: CGFloat) {
        centerContent()
        updateDetail(forZoom: scale)
        isFitted = scale <= minimumZoomScale * 1.001
    }
}
