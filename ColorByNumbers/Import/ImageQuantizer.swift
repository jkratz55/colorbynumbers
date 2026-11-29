import CoreGraphics
import Foundation
import ImageIO

/// Turns a photo into a color-by-number picture: a small grid in a handful of colors.
///
/// The photo is shrunk to a few samples per cell, the samples are grouped into
/// colors in OKLab (where distances match how different colors look), each cell
/// takes the color most of its samples agree on, and stray specks are tidied away.
nonisolated enum ImageQuantizer {
    nonisolated struct Options: Sendable, Equatable {
        /// Cells along each side of the (square) picture.
        var gridSize: Int
        /// The most colors the picture may use. It can end up with fewer.
        var colorCount: Int
        /// Makes the result repeatable.
        var seed: UInt64 = 0x5EED

        static let easy = Options(gridSize: 20, colorCount: 6)
        static let medium = Options(gridSize: 28, colorCount: 10)
        static let hard = Options(gridSize: 40, colorCount: 14)
        static let expert = Options(gridSize: 56, colorCount: 20)
    }

    nonisolated struct Result: Sendable, Equatable {
        var width: Int
        var height: Int
        /// Most-used color first, so number 1 is the biggest area.
        var palette: [RGBColor]
        /// One number per cell, `1...palette.count`.
        var cells: [UInt8]
    }

    nonisolated enum Failure: Error {
        case unreadableImage
    }

    /// Samples taken along each side of a cell.
    static let supersampling = 4

    private static let maxIterations = 14
    /// Colors closer than this (in OKLab) look the same to a child and are merged.
    private static let mergeDistance: Float = 0.05
    /// A speck that differs from its surroundings by more than this is a detail
    /// worth keeping (an eye, a highlight) rather than noise.
    private static let detailContrast: Float = 0.24

    // MARK: Entry points

    /// Decodes a photo, crops the centre square and converts it. Runs off the main actor.
    @concurrent
    static func makePicture(from imageData: Data, options: Options) async throws -> Result {
        let side = options.gridSize * supersampling
        let rgba = try decodeCentreSquare(imageData, side: side)
        return quantize(rgba: rgba, side: side, options: options)
    }

    /// The centre square of an image as `side × side` RGBA bytes, the right way up.
    static func decodeCentreSquare(_ data: Data, side: Int) throws -> [UInt8] {
        let thumbnailOptions: [CFString: Any] = [
            kCGImageSourceCreateThumbnailFromImageAlways: true,
            kCGImageSourceCreateThumbnailWithTransform: true,
            kCGImageSourceThumbnailMaxPixelSize: max(1024, side * 2),
        ]
        guard side > 0,
              let source = CGImageSourceCreateWithData(data as CFData, nil),
              let image = CGImageSourceCreateThumbnailAtIndex(source, 0, thumbnailOptions as CFDictionary)
        else { throw Failure.unreadableImage }

        let cropSide = min(image.width, image.height)
        let crop = CGRect(
            x: (image.width - cropSide) / 2,
            y: (image.height - cropSide) / 2,
            width: cropSide,
            height: cropSide
        )
        guard cropSide > 0, let square = image.cropping(to: crop),
              let colorSpace = CGColorSpace(name: CGColorSpace.sRGB)
        else { throw Failure.unreadableImage }

        var pixels = [UInt8](repeating: 255, count: side * side * 4)
        let drawn = pixels.withUnsafeMutableBytes { buffer -> Bool in
            guard let context = CGContext(
                data: buffer.baseAddress,
                width: side,
                height: side,
                bitsPerComponent: 8,
                bytesPerRow: side * 4,
                space: colorSpace,
                bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue
            ) else { return false }

            // Transparent images are flattened onto white.
            context.setFillColor(red: 1, green: 1, blue: 1, alpha: 1)
            context.fill(CGRect(x: 0, y: 0, width: side, height: side))
            context.interpolationQuality = .high
            context.draw(square, in: CGRect(x: 0, y: 0, width: side, height: side))
            return true
        }
        guard drawn else { throw Failure.unreadableImage }
        return pixels
    }

    /// Converts `side × side` RGBA samples (a multiple of `gridSize` on each side).
    static func quantize(rgba: [UInt8], side: Int, options: Options) -> Result {
        let grid = max(1, options.gridSize)
        let perCell = max(1, side / grid)
        precondition(side == grid * perCell && rgba.count == side * side * 4, "Samples must cover the grid exactly")

        let sampleCount = side * side
        var lab = [Float](repeating: 0, count: sampleCount * 3)
        for index in 0..<sampleCount {
            let color = OKLab(RGBColor(r: rgba[index * 4], g: rgba[index * 4 + 1], b: rgba[index * 4 + 2]))
            lab[index * 3] = color.l
            lab[index * 3 + 1] = color.a
            lab[index * 3 + 2] = color.b
        }

        // Start with several times more groups than wanted, then merge the most
        // similar ones. Asking for the final number directly lets big areas hog the
        // palette with near-identical shades while small, distinct colors get lost.
        let wanted = min(max(2, options.colorCount), Puzzle.maxColorCount)
        let groups = cluster(lab: lab, count: min(wanted * 3, 60), seed: options.seed)
        var centroids = reduce(groups.centroids, weights: groups.weights, to: wanted)
        centroids = settle(centroids, lab: lab, iterations: 3).centroids

        // Each cell takes the color most of its samples agree on. Averaging the
        // samples instead would invent muddy in-between colors along every edge.
        var cells = [Int](repeating: 0, count: grid * grid)
        var votes = [Int](repeating: 0, count: centroids.count)
        for row in 0..<grid {
            for column in 0..<grid {
                for index in votes.indices { votes[index] = 0 }
                for sampleRow in (row * perCell)..<((row + 1) * perCell) {
                    for sampleColumn in (column * perCell)..<((column + 1) * perCell) {
                        let sample = (sampleRow * side + sampleColumn) * 3
                        votes[nearest(to: lab, at: sample, in: centroids)] += 1
                    }
                }
                cells[row * grid + column] = votes.indices.max { votes[$0] < votes[$1] } ?? 0
            }
        }

        removeSpecks(in: &cells, grid: grid, centroids: centroids)
        dropRareColors(in: &cells, centroids: centroids, minimumCells: max(3, grid * grid / 500))

        // Number the colors from most used to least, skipping any that ended up unused
        // or that round to the same on-screen color as one already taken.
        var usage = [Int](repeating: 0, count: centroids.count)
        for cell in cells { usage[cell] += 1 }
        let order = centroids.indices.filter { usage[$0] > 0 }.sorted { usage[$0] > usage[$1] }

        var palette: [RGBColor] = []
        var numberForCluster = [Int](repeating: 0, count: centroids.count)
        for clusterIndex in order {
            let color = centroids[clusterIndex].brightened.rgb
            if let existing = palette.firstIndex(of: color) {
                numberForCluster[clusterIndex] = existing + 1
            } else {
                palette.append(color)
                numberForCluster[clusterIndex] = palette.count
            }
        }

        return Result(
            width: grid,
            height: grid,
            palette: palette,
            cells: cells.map { UInt8(numberForCluster[$0]) }
        )
    }

    // MARK: Steps

    /// k-means with k-means++ seeding.
    private static func cluster(lab: [Float], count: Int, seed: UInt64) -> (centroids: [OKLab], weights: [Double]) {
        let sampleCount = lab.count / 3
        guard sampleCount > 0 else { return ([OKLab(l: 1, a: 0, b: 0)], [1]) }
        var random = SplitMix64(seed: seed)

        func sample(_ index: Int) -> OKLab {
            OKLab(l: lab[index * 3], a: lab[index * 3 + 1], b: lab[index * 3 + 2])
        }

        // Seeding: each new centre is drawn with odds proportional to how badly the
        // existing centres serve that sample.
        var centroids = [sample(Int(random.next() % UInt64(sampleCount)))]
        var distances = [Float](repeating: .greatestFiniteMagnitude, count: sampleCount)
        while centroids.count < count {
            let newest = centroids[centroids.count - 1]
            var total: Double = 0
            for index in 0..<sampleCount {
                let distance = sample(index).distanceSquared(to: newest)
                if distance < distances[index] { distances[index] = distance }
                total += Double(distances[index])
            }
            guard total > 1e-9 else { break } // fewer distinct colors than requested

            var target = random.nextUnit() * total
            var chosen = sampleCount - 1
            for index in 0..<sampleCount {
                target -= Double(distances[index])
                if target <= 0 {
                    chosen = index
                    break
                }
            }
            centroids.append(sample(chosen))
        }

        return settle(centroids, lab: lab, iterations: maxIterations)
    }

    /// Lloyd's algorithm: assign every sample to its nearest centre, move each
    /// centre to the middle of its samples, repeat. Vivid samples pull a little
    /// harder, so small bright details are not averaged away by large dull areas.
    private static func settle(
        _ start: [OKLab],
        lab: [Float],
        iterations: Int
    ) -> (centroids: [OKLab], weights: [Double]) {
        let sampleCount = lab.count / 3
        var centroids = start
        var weights = [Double](repeating: 0, count: centroids.count)
        var assignment = [Int](repeating: -1, count: sampleCount)

        for _ in 0..<iterations {
            var changed = 0
            var sums = [Double](repeating: 0, count: centroids.count * 3)
            weights = [Double](repeating: 0, count: centroids.count)

            for index in 0..<sampleCount {
                let offset = index * 3
                let best = nearest(to: lab, at: offset, in: centroids)
                if assignment[index] != best {
                    assignment[index] = best
                    changed += 1
                }
                let a = lab[offset + 1]
                let b = lab[offset + 2]
                let weight = Double(1 + 2 * (a * a + b * b).squareRoot())
                sums[best * 3] += Double(lab[offset]) * weight
                sums[best * 3 + 1] += Double(a) * weight
                sums[best * 3 + 2] += Double(b) * weight
                weights[best] += weight
            }

            for index in centroids.indices where weights[index] > 0 {
                centroids[index] = OKLab(
                    l: Float(sums[index * 3] / weights[index]),
                    a: Float(sums[index * 3 + 1] / weights[index]),
                    b: Float(sums[index * 3 + 2] / weights[index])
                )
            }
            if changed * 1000 < sampleCount { break }
        }
        return (centroids, weights)
    }

    /// Merges the two most similar groups, again and again, until no more than
    /// `limit` remain and none of them look alike.
    private static func reduce(_ input: [OKLab], weights inputWeights: [Double], to limit: Int) -> [OKLab] {
        // Groups that attracted no samples carry no information.
        var centroids: [OKLab] = []
        var weights: [Double] = []
        for (centroid, weight) in zip(input, inputWeights) where weight > 0 {
            centroids.append(centroid)
            weights.append(weight)
        }
        guard !centroids.isEmpty else { return Array(input.prefix(1)) }

        let alike = mergeDistance * mergeDistance
        while centroids.count > 1 {
            var first = 0
            var second = 1
            var closest = Float.greatestFiniteMagnitude
            for i in centroids.indices {
                for j in (i + 1)..<centroids.count {
                    let distance = centroids[i].distanceSquared(to: centroids[j])
                    if distance < closest {
                        closest = distance
                        first = i
                        second = j
                    }
                }
            }
            guard centroids.count > limit || closest < alike else { break }

            let total = weights[first] + weights[second]
            let share = Float(weights[first] / total)
            let a = centroids[first]
            let b = centroids[second]
            centroids[first] = OKLab(
                l: a.l * share + b.l * (1 - share),
                a: a.a * share + b.a * (1 - share),
                b: a.b * share + b.b * (1 - share)
            )
            weights[first] = total
            centroids.remove(at: second)
            weights.remove(at: second)
        }
        return centroids
    }

    private static func nearest(to lab: [Float], at offset: Int, in centroids: [OKLab]) -> Int {
        let l = lab[offset]
        let a = lab[offset + 1]
        let b = lab[offset + 2]
        var best = 0
        var bestDistance = Float.greatestFiniteMagnitude
        for (index, centroid) in centroids.enumerated() {
            let dl = l - centroid.l
            let da = a - centroid.a
            let db = b - centroid.b
            let distance = dl * dl + da * da + db * db
            if distance < bestDistance {
                bestDistance = distance
                best = index
            }
        }
        return best
    }

    /// Absorbs one- and two-cell islands into whatever surrounds them, unless they
    /// stand out strongly enough to be a real detail.
    private static func removeSpecks(in cells: inout [Int], grid: Int, centroids: [OKLab]) {
        let largestSpeck = grid >= 32 ? 2 : 1
        var visited = [Bool](repeating: false, count: cells.count)

        func neighbours(of cell: Int) -> [Int] {
            let column = cell % grid
            let row = cell / grid
            var result: [Int] = []
            if column > 0 { result.append(cell - 1) }
            if column < grid - 1 { result.append(cell + 1) }
            if row > 0 { result.append(cell - grid) }
            if row < grid - 1 { result.append(cell + grid) }
            return result
        }

        for start in cells.indices where !visited[start] {
            let color = cells[start]
            var island = [start]
            var border: [Int: Int] = [:]
            visited[start] = true
            var cursor = 0
            while cursor < island.count {
                for neighbour in neighbours(of: island[cursor]) {
                    if cells[neighbour] == color {
                        if !visited[neighbour] {
                            visited[neighbour] = true
                            island.append(neighbour)
                        }
                    } else {
                        border[cells[neighbour], default: 0] += 1
                    }
                }
                cursor += 1
            }

            guard island.count <= largestSpeck,
                  let surrounding = border.max(by: { ($0.value, -$0.key) < ($1.value, -$1.key) })?.key,
                  centroids[color].distanceSquared(to: centroids[surrounding]) < detailContrast * detailContrast
            else { continue }
            for cell in island {
                cells[cell] = surrounding
            }
        }
    }

    /// A color with only a few cells is a chore to hunt for; fold it into its
    /// closest relative.
    private static func dropRareColors(in cells: inout [Int], centroids: [OKLab], minimumCells: Int) {
        while true {
            var usage = [Int](repeating: 0, count: centroids.count)
            for cell in cells { usage[cell] += 1 }
            let used = usage.indices.filter { usage[$0] > 0 }
            guard used.count > 2,
                  let rarest = used.min(by: { usage[$0] < usage[$1] }),
                  usage[rarest] < minimumCells,
                  let replacement = used.filter({ $0 != rarest }).min(by: {
                      centroids[$0].distanceSquared(to: centroids[rarest]) < centroids[$1].distanceSquared(to: centroids[rarest])
                  })
            else { return }

            for index in cells.indices where cells[index] == rarest {
                cells[index] = replacement
            }
        }
    }
}

/// A color in OKLab: `l` is lightness, `a` and `b` are the green–red and
/// blue–yellow axes. Straight-line distance tracks perceived difference.
nonisolated struct OKLab: Sendable, Equatable {
    var l: Float
    var a: Float
    var b: Float

    init(l: Float, a: Float, b: Float) {
        self.l = l
        self.a = a
        self.b = b
    }

    init(_ color: RGBColor) {
        let r = Self.linear[Int(color.r)]
        let g = Self.linear[Int(color.g)]
        let b = Self.linear[Int(color.b)]

        let long = cbrtf(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
        let medium = cbrtf(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
        let short = cbrtf(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)

        self.l = 0.2104542553 * long + 0.7936177850 * medium - 0.0040720468 * short
        self.a = 1.9779984951 * long - 2.4285922050 * medium + 0.4505937099 * short
        self.b = 0.0259040371 * long + 0.7827717662 * medium - 0.8086757660 * short
    }

    var rgb: RGBColor {
        let long = l + 0.3963377774 * a + 0.2158037573 * b
        let medium = l - 0.1055613458 * a - 0.0638541728 * b
        let short = l - 0.0894841775 * a - 1.2914855480 * b
        let l3 = long * long * long
        let m3 = medium * medium * medium
        let s3 = short * short * short

        func encode(_ value: Float) -> UInt8 {
            let clamped = min(1, max(0, value))
            let srgb = clamped <= 0.0031308 ? clamped * 12.92 : 1.055 * powf(clamped, 1 / 2.4) - 0.055
            return UInt8((min(1, max(0, srgb)) * 255).rounded())
        }
        return RGBColor(
            r: encode(4.0767416621 * l3 - 3.3077115913 * m3 + 0.2309699292 * s3),
            g: encode(-1.2684380046 * l3 + 2.6097574011 * m3 - 0.3413193965 * s3),
            b: encode(-0.0041960863 * l3 - 0.7034186147 * m3 + 1.7076147010 * s3)
        )
    }

    /// Slightly more colorful. Averaging many photo pixels dulls a color; this puts
    /// some of the life back so the palette looks inviting. Colors that are already
    /// vivid are left alone, since pushing them further would only distort them.
    var brightened: OKLab {
        let chroma = (a * a + b * b).squareRoot()
        let boost = 1 + 0.15 * max(0, 1 - chroma / 0.18)
        return OKLab(l: l, a: a * boost, b: b * boost)
    }

    func distanceSquared(to other: OKLab) -> Float {
        let dl = l - other.l
        let da = a - other.a
        let db = b - other.b
        return dl * dl + da * da + db * db
    }

    /// sRGB byte to linear light.
    private static let linear: [Float] = (0...255).map { byte in
        let value = Float(byte) / 255
        return value <= 0.04045 ? value / 12.92 : powf((value + 0.055) / 1.055, 2.4)
    }
}

/// A small, fast, seedable random number generator, so conversions are repeatable.
nonisolated struct SplitMix64: Sendable {
    private var state: UInt64

    init(seed: UInt64) {
        state = seed
    }

    mutating func next() -> UInt64 {
        state &+= 0x9E37_79B9_7F4A_7C15
        var z = state
        z = (z ^ (z >> 30)) &* 0xBF58_476D_1CE4_E5B9
        z = (z ^ (z >> 27)) &* 0x94D0_49BB_1331_11EB
        return z ^ (z >> 31)
    }

    /// A value in `0..<1`.
    mutating func nextUnit() -> Double {
        Double(next() >> 11) / Double(1 << 53)
    }
}
