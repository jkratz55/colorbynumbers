import AVFoundation
import Observation

/// Builds short sound effects out of sine waves, so the app ships no audio files.
nonisolated enum ToneSynth {
    nonisolated struct Note {
        var frequency: Double
        var start: Double
        var duration: Double
        var gain: Double = 1
    }

    static let sampleRate: Double = 44_100

    /// Mixes bell-like notes: a quick attack, an exponential decay, and a quiet
    /// octave overtone for sparkle.
    static func samples(for notes: [Note], volume: Double = 0.5) -> [Float] {
        let length = notes.map { $0.start + $0.duration }.max() ?? 0
        var output = [Float](repeating: 0, count: Int(length * sampleRate) + 1)

        for note in notes {
            let first = Int(note.start * sampleRate)
            let count = Int(note.duration * sampleRate)
            let attack = max(1, Int(0.004 * sampleRate))
            for index in 0..<count where first + index < output.count {
                let time = Double(index) / sampleRate
                let envelope = min(1, Double(index) / Double(attack)) * exp(-5 * time / note.duration)
                let phase = 2 * Double.pi * note.frequency * time
                let wave = sin(phase) + 0.28 * sin(2 * phase)
                output[first + index] += Float(wave * envelope * note.gain * volume)
            }
        }

        // Keep loud chords from clipping.
        let peak = output.map(abs).max() ?? 0
        if peak > 0.95 {
            let scale = 0.95 / peak
            output = output.map { $0 * scale }
        }
        return output
    }
}

/// Plays the game's sound effects.
@Observable
final class SoundPlayer {
    private static let enabledKey = "soundEnabled"
    /// A pentatonic ladder: each cell filled in one stroke plays the next rung.
    private static let popRatios: [Double] = [1, 9.0 / 8, 5.0 / 4, 3.0 / 2, 5.0 / 3, 2, 9.0 / 4, 5.0 / 2, 3, 10.0 / 3, 4]
    private static let minimumPopInterval: TimeInterval = 0.05
    private static let voiceCount = 6

    var isEnabled: Bool {
        didSet { defaults.set(isEnabled, forKey: Self.enabledKey) }
    }

    @ObservationIgnored private let defaults: UserDefaults

    @ObservationIgnored private let engine = AVAudioEngine()
    @ObservationIgnored private var voices: [AVAudioPlayerNode] = []
    @ObservationIgnored private var nextVoice = 0
    @ObservationIgnored private var format: AVAudioFormat?
    @ObservationIgnored private var isPrepared = false

    @ObservationIgnored private var pops: [AVAudioPCMBuffer] = []
    @ObservationIgnored private var selectSound: AVAudioPCMBuffer?
    @ObservationIgnored private var nudgeSound: AVAudioPCMBuffer?
    @ObservationIgnored private var colorDoneSound: AVAudioPCMBuffer?
    @ObservationIgnored private var pictureDoneSound: AVAudioPCMBuffer?

    @ObservationIgnored private var popStep = 0
    @ObservationIgnored private var lastPopTime: TimeInterval = 0

    /// - Parameter defaults: Where the on/off choice is remembered.
    init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
        isEnabled = defaults.object(forKey: Self.enabledKey) as? Bool ?? true
    }

    // MARK: Effects

    /// A cell was filled. Call repeatedly during a stroke for a rising run of notes.
    func playPop() {
        let now = ProcessInfo.processInfo.systemUptime
        guard now - lastPopTime >= Self.minimumPopInterval else { return }
        if now - lastPopTime > 0.7 {
            popStep = 0
        }
        lastPopTime = now
        guard prepareIfNeeded(), !pops.isEmpty else { return }
        play(pops[min(popStep, pops.count - 1)])
        popStep += 1
    }

    /// The finger lifted; the next stroke starts from the bottom of the ladder.
    func endStroke() {
        popStep = 0
    }

    func playSelect() {
        guard prepareIfNeeded() else { return }
        play(selectSound)
    }

    func playNudge() {
        guard prepareIfNeeded() else { return }
        play(nudgeSound)
    }

    func playColorDone() {
        guard prepareIfNeeded() else { return }
        play(colorDoneSound)
    }

    func playPictureDone() {
        guard prepareIfNeeded() else { return }
        play(pictureDoneSound)
    }

    /// The picture was saved to Photos.
    func playSaved() {
        guard prepareIfNeeded() else { return }
        play(colorDoneSound)
    }

    // MARK: Engine

    private func prepareIfNeeded() -> Bool {
        guard isEnabled else { return false }
        if !isPrepared {
            prepare()
        }
        if isPrepared, !engine.isRunning {
            try? engine.start()
        }
        return isPrepared && engine.isRunning
    }

    private func prepare() {
        guard let format = AVAudioFormat(standardFormatWithSampleRate: ToneSynth.sampleRate, channels: 1) else { return }
        self.format = format

        // Ambient: obeys the silent switch and never interrupts the family's music.
        try? AVAudioSession.sharedInstance().setCategory(.ambient, options: [.mixWithOthers])
        try? AVAudioSession.sharedInstance().setActive(true)

        voices = (0..<Self.voiceCount).map { _ in
            let voice = AVAudioPlayerNode()
            engine.attach(voice)
            engine.connect(voice, to: engine.mainMixerNode, format: format)
            return voice
        }

        let base = 523.25 // C5
        pops = Self.popRatios.compactMap { ratio in
            buffer([.init(frequency: base * ratio, start: 0, duration: 0.14)], volume: 0.4)
        }
        selectSound = buffer([.init(frequency: 880, start: 0, duration: 0.09)], volume: 0.3)
        nudgeSound = buffer([
            .init(frequency: 392, start: 0, duration: 0.12),
            .init(frequency: 523.25, start: 0.09, duration: 0.16),
        ], volume: 0.32)
        colorDoneSound = buffer([
            .init(frequency: 659.25, start: 0, duration: 0.2),
            .init(frequency: 783.99, start: 0.09, duration: 0.2),
            .init(frequency: 1046.5, start: 0.18, duration: 0.42),
        ], volume: 0.42)
        pictureDoneSound = buffer([
            .init(frequency: 523.25, start: 0, duration: 0.3),
            .init(frequency: 659.25, start: 0.12, duration: 0.3),
            .init(frequency: 783.99, start: 0.24, duration: 0.3),
            .init(frequency: 1046.5, start: 0.36, duration: 0.9),
            .init(frequency: 783.99, start: 0.36, duration: 0.9, gain: 0.6),
            .init(frequency: 1318.5, start: 0.62, duration: 1.1, gain: 0.8),
            .init(frequency: 1568, start: 0.84, duration: 1.4, gain: 0.7),
        ], volume: 0.4)

        engine.prepare()
        do {
            try engine.start()
            isPrepared = true
        } catch {
            isPrepared = false
        }
    }

    private func buffer(_ notes: [ToneSynth.Note], volume: Double) -> AVAudioPCMBuffer? {
        let samples = ToneSynth.samples(for: notes, volume: volume)
        guard let format,
              let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(samples.count)),
              let channel = buffer.floatChannelData?[0]
        else { return nil }

        buffer.frameLength = AVAudioFrameCount(samples.count)
        for (index, sample) in samples.enumerated() {
            channel[index] = sample
        }
        return buffer
    }

    private func play(_ buffer: AVAudioPCMBuffer?) {
        guard let buffer, !voices.isEmpty else { return }
        let voice = voices[nextVoice]
        nextVoice = (nextVoice + 1) % voices.count
        voice.scheduleBuffer(buffer, at: nil, options: .interrupts, completionHandler: nil)
        if !voice.isPlaying {
            voice.play()
        }
    }
}
