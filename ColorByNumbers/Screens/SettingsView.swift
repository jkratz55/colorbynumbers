import SwiftData
import SwiftUI

/// The grown-ups' corner: sound, and clearing saved progress.
struct SettingsView: View {
    @Environment(\.dismiss) private var dismiss
    @Environment(\.modelContext) private var modelContext
    @Environment(SoundPlayer.self) private var sounds

    @Query private var progressRecords: [PuzzleProgress]
    @State private var isConfirmingReset = false

    var body: some View {
        @Bindable var sounds = sounds

        NavigationStack {
            Form {
                Section {
                    Toggle("Sound effects", systemImage: "speaker.wave.2.fill", isOn: $sounds.isEnabled)
                }

                Section {
                    Button("Start every picture over", systemImage: "arrow.counterclockwise", role: .destructive) {
                        isConfirmingReset = true
                    }
                    .disabled(progressRecords.isEmpty)
                } footer: {
                    Text("Clears the coloring on all pictures. Pictures made from photos are kept.")
                }

                Section {
                    LabeledContent("Version", value: Self.version)
                } footer: {
                    Text("No ads. No purchases. Nothing leaves this iPad.")
                }
            }
            .navigationTitle("Settings")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button("Done") { dismiss() }
                }
            }
            .confirmationDialog(
                "Start every picture over?",
                isPresented: $isConfirmingReset,
                titleVisibility: .visible
            ) {
                Button("Start over", role: .destructive, action: resetProgress)
                Button("Cancel", role: .cancel) {}
            } message: {
                Text("All coloring will be cleared. This can't be undone.")
            }
        }
    }

    private static var version: String {
        Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "1.0"
    }

    private func resetProgress() {
        for record in progressRecords {
            modelContext.delete(record)
        }
        try? modelContext.save()
    }
}
