// Draws the app icon: a pixel heart that is half colored in.
//
//   swift Tools/make-icon.swift ColorByNumbers/Assets.xcassets/AppIcon.appiconset/AppIcon.png

import AppKit
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers

let side = 1024
guard CommandLine.arguments.count == 2 else {
    print("usage: swift make-icon.swift <output.png>")
    exit(1)
}

let space = CGColorSpace(name: CGColorSpace.sRGB)!
let context = CGContext(
    data: nil, width: side, height: side, bitsPerComponent: 8, bytesPerRow: 0,
    space: space, bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue
)!

func color(_ hex: UInt32, alpha: CGFloat = 1) -> CGColor {
    CGColor(
        red: CGFloat((hex >> 16) & 0xFF) / 255,
        green: CGFloat((hex >> 8) & 0xFF) / 255,
        blue: CGFloat(hex & 0xFF) / 255,
        alpha: alpha
    )
}

// Background: sky blue at the top running into violet.
let gradient = CGGradient(
    colorsSpace: space,
    colors: [color(0x52B6FF), color(0x7C6CF2)] as CFArray,
    locations: [0, 1]
)!
context.drawLinearGradient(gradient, start: CGPoint(x: 0, y: side), end: CGPoint(x: side, y: 0), options: [])

// The sheet of paper.
let paper = CGRect(x: 132, y: 132, width: 760, height: 760)
let paperPath = CGPath(roundedRect: paper, cornerWidth: 120, cornerHeight: 120, transform: nil)
context.saveGState()
context.setShadow(offset: CGSize(width: 0, height: -24), blur: 60, color: color(0x1B1464, alpha: 0.35))
context.setFillColor(color(0xFFFFFF))
context.addPath(paperPath)
context.fillPath()
context.restoreGState()

// The heart. `#` cells are already colored; digits are still waiting.
let heart = [
    ".##.11.",
    "#2##111",
    "###1111",
    ".##111.",
    "..#11..",
    "...1...",
]
let cell: CGFloat = 86
let columns = CGFloat(heart[0].count)
let rows = CGFloat(heart.count)
let originX = paper.midX - columns * cell / 2
let topY = paper.midY + rows * cell / 2 - 6

NSGraphicsContext.current = NSGraphicsContext(cgContext: context, flipped: false)
let baseFont = NSFont.systemFont(ofSize: 50, weight: .heavy)
let font = baseFont.fontDescriptor.withDesign(.rounded).flatMap { NSFont(descriptor: $0, size: 50) } ?? baseFont
let attributes: [NSAttributedString.Key: Any] = [
    .font: font,
    .foregroundColor: NSColor(white: 0.25, alpha: 1),
]

for (rowIndex, row) in heart.enumerated() {
    for (columnIndex, symbol) in row.enumerated() where symbol != "." {
        let rect = CGRect(
            x: originX + CGFloat(columnIndex) * cell,
            y: topY - CGFloat(rowIndex + 1) * cell,
            width: cell,
            height: cell
        ).insetBy(dx: 3, dy: 3)
        let path = CGPath(roundedRect: rect, cornerWidth: 14, cornerHeight: 14, transform: nil)

        switch symbol {
        case "#":
            context.setFillColor(color(0xF44336))
        case "2":
            context.setFillColor(color(0xFFCDD2))
        default:
            context.setFillColor(color(0xDADFE8))
        }
        context.addPath(path)
        context.fillPath()

        if symbol == "1" {
            let text = "1" as NSString
            let size = text.size(withAttributes: attributes)
            text.draw(
                at: CGPoint(x: rect.midX - size.width / 2, y: rect.midY - size.height / 2),
                withAttributes: attributes
            )
        }
    }
}

let url = URL(fileURLWithPath: CommandLine.arguments[1])
let destination = CGImageDestinationCreateWithURL(url as CFURL, UTType.png.identifier as CFString, 1, nil)!
CGImageDestinationAddImage(destination, context.makeImage()!, nil)
guard CGImageDestinationFinalize(destination) else {
    print("Could not write \(url.path)")
    exit(1)
}
print("Wrote \(url.path)")
