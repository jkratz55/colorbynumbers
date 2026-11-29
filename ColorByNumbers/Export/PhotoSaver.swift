import CoreGraphics
import Foundation
import ImageIO
import Photos
import UniformTypeIdentifiers

/// Puts finished pictures into the photo library.
///
/// Only permission to add is requested, so the app can never look at the family's
/// photos.
nonisolated enum PhotoSaver {
    nonisolated enum Failure: Error, Equatable {
        /// Photos access has been turned down, or is restricted on this iPad.
        case notAllowed
        case couldNotEncode
    }

    /// Saves the image, asking for permission the first time.
    static func save(_ image: CGImage) async throws {
        guard let data = pngData(for: image) else { throw Failure.couldNotEncode }

        let status = await PHPhotoLibrary.requestAuthorization(for: .addOnly)
        guard status == .authorized || status == .limited else { throw Failure.notAllowed }

        try await PHPhotoLibrary.shared().performChanges {
            PHAssetCreationRequest.forAsset().addResource(with: .photo, data: data, options: nil)
        }
    }

    /// PNG keeps the hard edges of pixel art; JPEG would smear them.
    static func pngData(for image: CGImage) -> Data? {
        let data = NSMutableData()
        guard let destination = CGImageDestinationCreateWithData(data, UTType.png.identifier as CFString, 1, nil) else {
            return nil
        }
        CGImageDestinationAddImage(destination, image, nil)
        return CGImageDestinationFinalize(destination) ? data as Data : nil
    }
}
