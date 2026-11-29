import Foundation
import SwiftData

/// Version 1 of what the app saves. When a model changes shape, add `AppSchemaV2`
/// and a migration stage rather than editing this one, so saved pictures survive
/// app updates.
nonisolated enum AppSchemaV1: VersionedSchema {
    static let versionIdentifier = Schema.Version(1, 0, 0)

    static var models: [any PersistentModel.Type] {
        [PuzzleProgress.self, CustomPuzzle.self]
    }
}

nonisolated enum AppMigrationPlan: SchemaMigrationPlan {
    static var schemas: [any VersionedSchema.Type] {
        [AppSchemaV1.self]
    }

    static var stages: [MigrationStage] {
        []
    }
}

enum AppStore {
    /// Opens the saved data. If the store cannot be opened the app still starts,
    /// with a temporary empty store, rather than refusing to launch; the file on
    /// disk is left untouched.
    static func makeContainer(inMemory: Bool = false) -> ModelContainer {
        let schema = Schema(versionedSchema: AppSchemaV1.self)
        do {
            let configuration = ModelConfiguration(schema: schema, isStoredInMemoryOnly: inMemory)
            return try ModelContainer(for: schema, migrationPlan: AppMigrationPlan.self, configurations: [configuration])
        } catch {
            let fallback = ModelConfiguration(schema: schema, isStoredInMemoryOnly: true)
            do {
                return try ModelContainer(for: schema, configurations: [fallback])
            } catch {
                fatalError("Could not create even a temporary store: \(error)")
            }
        }
    }
}
