import SwiftUI

/// The row of numbered colors along the bottom of the coloring screen.
struct PaletteBar: View {
    let session: ColoringSession
    let nudgedNumber: Int
    let nudgeCount: Int
    let onSelect: (Int) -> Void

    var body: some View {
        ScrollViewReader { scroller in
            // Hug the chips when they fit; scroll sideways when they do not.
            ViewThatFits(in: .horizontal) {
                chips
                ScrollView(.horizontal) {
                    chips
                }
                .scrollIndicators(.hidden)
            }
            .onChange(of: session.selectedNumber) { _, number in
                withAnimation(.snappy) {
                    scroller.scrollTo(number, anchor: .center)
                }
            }
            .onChange(of: nudgeCount) {
                withAnimation(.snappy) {
                    scroller.scrollTo(nudgedNumber, anchor: .center)
                }
            }
            .onAppear {
                scroller.scrollTo(session.selectedNumber, anchor: .center)
            }
        }
        .glassEffect(.regular, in: .rect(cornerRadius: 44))
    }

    private var chips: some View {
        HStack(spacing: 6) {
            ForEach(Array(session.puzzle.palette.enumerated()), id: \.offset) { index, color in
                let number = index + 1
                ColorChip(
                    number: number,
                    color: color,
                    remaining: session.remaining[number],
                    total: session.puzzle.counts[number],
                    isSelected: session.selectedNumber == number,
                    nudge: nudgedNumber == number ? nudgeCount : 0
                ) {
                    onSelect(number)
                }
                .id(number)
            }
        }
        .padding(.horizontal, 14)
        .padding(.vertical, 10)
    }
}

/// One color in the palette: its number, how much of it is done, and whether it is
/// the one in hand.
struct ColorChip: View {
    let number: Int
    let color: RGBColor
    let remaining: Int
    let total: Int
    let isSelected: Bool
    /// Changes when the chip should wiggle to say "this is the color you tapped".
    let nudge: Int
    let action: () -> Void

    private var isDone: Bool { remaining == 0 }

    private var fractionDone: Double {
        total > 0 ? Double(total - remaining) / Double(total) : 1
    }

    var body: some View {
        Button(action: action) {
            ZStack {
                Circle()
                    .fill(Color(color))
                Circle()
                    .strokeBorder(.black.opacity(0.14), lineWidth: 1.5)

                if isDone {
                    Image(systemName: "checkmark")
                        .font(.system(size: 24, weight: .heavy))
                } else {
                    Text("\(number)")
                        .font(Theme.title(number < 10 ? 28 : 24))
                        .minimumScaleFactor(0.6)
                }
            }
            .foregroundStyle(color.prefersDarkText ? Theme.ink : .white)
            .frame(width: 56, height: 56)
            .padding(7)
            .background {
                // The ring fills up as the color is used.
                Circle()
                    .strokeBorder(isSelected ? Theme.ink.opacity(0.18) : .clear, lineWidth: 5)
                Circle()
                    .inset(by: 2.5)
                    .trim(from: 0, to: fractionDone)
                    .stroke(
                        isSelected ? Theme.ink : Theme.softInk.opacity(0.55),
                        style: StrokeStyle(lineWidth: 5, lineCap: .round)
                    )
                    .rotationEffect(.degrees(-90))
                    .opacity(fractionDone > 0 && !isDone ? 1 : 0)
            }
            .scaleEffect(isSelected ? 1.12 : (isDone ? 0.86 : 0.94))
            .opacity(isDone && !isSelected ? 0.5 : 1)
            .contentShape(.circle)
        }
        .buttonStyle(.plain)
        .keyframeAnimator(initialValue: 0.0, trigger: nudge) { content, angle in
            content.rotationEffect(.degrees(angle))
        } keyframes: { _ in
            KeyframeTrack {
                CubicKeyframe(-14, duration: 0.08)
                CubicKeyframe(14, duration: 0.14)
                CubicKeyframe(-9, duration: 0.12)
                CubicKeyframe(6, duration: 0.1)
                CubicKeyframe(0, duration: 0.1)
            }
        }
        .animation(.snappy(duration: 0.25), value: isSelected)
        .animation(.snappy(duration: 0.25), value: isDone)
        .accessibilityLabel(isDone ? "Color \(number), finished" : "Color \(number), \(remaining) left")
        .accessibilityAddTraits(isSelected ? .isSelected : [])
    }
}
