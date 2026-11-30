# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

An ad-free pixel-grid color-by-number game for iPad, built for the owner's own children (ages 5–10). SwiftUI app with a UIKit board, SwiftData for persistence, no third-party dependencies.

Product guardrails (decided by the owner; ask before crossing any of them):

- Family devices only (Xcode / TestFlight). No App Store compliance work.
- iPad only, portrait and landscape, iOS 26.0 minimum. No iPhone layouts.
- One shared gallery per iPad. No accounts or kid profiles.
- No ads, network access, analytics, purchases or third-party dependencies.
- The app's look and its drawn pictures are original; nothing is copied from other coloring apps. Bundled pictures may also be converted from images that are in the public domain, never from licensed ones (Creative Commons included); every source is recorded in `Tools/picture-sources.md`.
- Designed for small children: big touch targets, no fail states, nothing that requires reading.

## Commands

The Mac has Xcode 27.2 with only the iOS 27.2 simulator runtime, so iOS 26 compatibility is enforced by the compiler's availability checks, never at runtime.

```sh
# Build
xcodebuild build -project ColorByNumbers.xcodeproj -scheme ColorByNumbers \
  -destination 'platform=iOS Simulator,name=iPad (A16)'

# Unit tests (Swift Testing, ~50 tests, fast)
xcodebuild test -project ColorByNumbers.xcodeproj -scheme ColorByNumbers \
  -destination 'platform=iOS Simulator,name=iPad (A16)' \
  -only-testing:ColorByNumbersTests

# One suite / one test (the trailing "()" is required for Swift Testing functions)
  -only-testing:ColorByNumbersTests/ColoringSessionTests
  '-only-testing:ColorByNumbersTests/ColoringSessionTests/aCellFillsOnlyOnce()'

# UI tests (XCTest, slow)
  -only-testing:ColorByNumbersUITests
```

Omitting `-only-testing` runs unit and UI tests together. There is no linter or formatter configured.

Debug-build launch arguments, handy for getting straight to a screen in the simulator:

```sh
xcrun simctl launch booted com.github.jkratz55.ColorByNumbers -openPuzzle builtin.cat
xcrun simctl launch booted com.github.jkratz55.ColorByNumbers -debugBoard 60   # generated stress-test grid
```

`-uiTesting` (any build) starts the app on an empty in-memory store.

### Picture tools

```sh
python3 Tools/make-pictures.py                                         # regenerate every bundled puzzle-*.json
Tools/picture-tool.sh sheet ColorByNumbers/Resources/Puzzles out.png   # validate all pictures + contact sheet
Tools/picture-tool.sh photo ~/Pictures/dog.jpg out.png                 # photo conversion at each difficulty
Tools/picture-tool.sh convert in.png puzzle-x.json x "Title" animals 56 20   # image → bundled picture (56 cells a side, ≤ 20 colors)
swift Tools/make-icon.swift ColorByNumbers/Assets.xcassets/AppIcon.appiconset/AppIcon.png
```

Use the contact sheet to look at pictures or photo-conversion changes without launching the app.

## Project file

- `ColorByNumbers.xcodeproj/project.xcproj` is Xcode's JSON project format. Change build settings through the Xcode MCP tools (`UpdateTargetBuildSetting`, `AddInfoPlist`, …) rather than editing it by hand.
- Targets use synchronized folders: a file added under `ColorByNumbers/`, `ColorByNumbersTests/` or `ColorByNumbersUITests/` joins that target automatically. Any `puzzle-*.json` under `ColorByNumbers/` is bundled and loaded.
- Info.plist keys come from `INFOPLIST_KEY_*` build settings; `ColorByNumbers/Info.plist` only holds the scene manifest (single window).

## Architecture

### Concurrency convention

The app target sets `SWIFT_DEFAULT_ACTOR_ISOLATION = MainActor`, so every type is main-actor unless it says otherwise. Pure data and algorithms (`Puzzle`, `RGBColor`, `PuzzleFile`, `PuzzleRenderer`, `StrokeRasterizer`, `ImageQuantizer`, `ToneSynth`, `PhotoSaver`, the SwiftData schema enums) are explicitly `nonisolated`; keep new code of that kind `nonisolated` too. The test target does not have that default, which is why every test suite is annotated `@MainActor`.

### Pictures

`Puzzle` (Models/) is the immutable picture: a row-major `[UInt8]` grid where `0` is an empty cell and `n` is painted with `palette[n - 1]`. Cell indices are persisted as `UInt16`, which caps a picture at 65,535 cells; palettes are capped at 99 colors.

Puzzles come from three places, kept apart by id prefix:

- `builtin.<id>`: bundled `puzzle-*.json`, decoded and validated by `PuzzleFile`, collected by `PuzzleLibrary`. Colors are numbered in order of first appearance in the rows. Most are drawn by `Tools/make-pictures.py`; the largest ones (48–64 cells a side, up to 28 colors) were converted from public-domain photos, paintings, prints and posters.
- `custom.<uuid>`: `CustomPuzzle` SwiftData rows made by the photo importer. Only the finished grid is stored, never the photo.
- `debug.board.<n>`: generated in DEBUG builds only.

The bundled JSON files are **generated** by `Tools/make-pictures.py`, which overwrites them on every run, so edit the drawing in the script rather than the JSON. (A `puzzle-*.json` with an id the script does not produce is left alone. That is how the converted pictures listed in `Tools/picture-sources.md` live: each of those files is the only copy of its picture, made once with `picture-tool.sh convert` and never regenerated.) A picture's `category` must be one of `PuzzleLibrary.categories`; `BundledPicturesTests` enforces that, plus child-friendly bounds (at least 50 cells to paint, longest side ≤ 64, ≤ 32 colors) and that every shelf offers a medium and a hard picture.

Never change the drawing of a picture that has already shipped: saved progress is a list of cell indices for that puzzle id, so `git status` after regenerating should show only new `puzzle-*.json` files. For the same reason, do not re-convert a shipped picture after changing `ImageQuantizer`.

### Progress and persistence

`PuzzleProgress` is keyed by the puzzle id string. Its `fillOrder` (little-endian `UInt16` cell indices, see `FillOrderCodec`) is the single source of truth: restoring a session, gallery thumbnails and the finish-screen replay are all derived from it. `filledCount` / `totalCount` are stored alongside only so the gallery can show badges without decoding. Saved orders are re-validated against the puzzle on load, so stale or damaged data degrades instead of crashing.

The SwiftData schema is versioned (`AppSchemaV1` in Models/AppSchema.swift). When a `@Model` changes shape, add `AppSchemaV2` and a migration stage instead of editing V1, so the children's saved pictures survive updates.

### The coloring screen

Three layers, deliberately separated:

- `ColoringSession` (Game/) holds the rules: a cell only ever fills with its own color, so there are no mistakes and no undo. `filled` and `fillOrder` are `@ObservationIgnored` because painting mutates them many times a second; SwiftUI only observes `selectedNumber`, `remaining` and `filledCount`.
- `ColoringModel` (Game/) is everything around the rules: loading and debounced saving (800 ms after a stroke ends, plus on disappear and when the scene leaves `.active`), sounds, auto-advance to the next color, hints, completion. "Start over" bumps `boardGeneration`, which is the board's SwiftUI `.id`, to rebuild it from scratch.
- `BoardView` (Board/) is a UIKit `UIScrollView` zooming a stack of `CALayer`s. `BoardCanvas` bridges it into SwiftUI; `BoardProxy` lets SwiftUI buttons call back into it (hint, zoom to fit).

The paint path bypasses SwiftUI entirely: `PaintGestureRecognizer` → `BoardView.paint` → `StrokeRasterizer` (cells under a round brush) → `ColoringSession.fill` → the newly filled cells go back to `BoardView.applyFills`, and `ColoringModel.handleFill` reacts with sound, advance and save. Keep per-cell work out of SwiftUI state.

Gestures: one finger paints, two fingers pan and pinch. `PaintGestureRecognizer` holds a touch back briefly so a quick second finger becomes a pinch, and `BoardView.gestureRecognizerShouldBegin` arbitrates once a stroke is committed. `RootView` overlays the coloring screen in a `ZStack` instead of using a navigation stack because the swipe-back gesture would fight with painting; don't introduce one.

### Rendering

`PuzzleRenderer` produces one-pixel-per-cell bitmaps that are always scaled with nearest-neighbor filtering. The board, gallery thumbnails (`ThumbnailCache`), the replay, the PNG export and the picture tool all draw from it, so a change there shows up everywhere.

### Shared with the macOS picture tool

`Tools/picture-tool.sh` compiles `Tools/PictureTool/main.swift` for macOS together with a fixed list of app sources: `RGBColor`, `Puzzle`, `PuzzleFile`, `PuzzleRenderer`, `ImageQuantizer`. Those files must stay free of UIKit, SwiftUI and SwiftData, and if one of them starts depending on another app file, add that file to the `sources` list in the script.

### Photo import and sound

- `ImageQuantizer` (Import/) converts a photo by clustering in OKLab with a fixed seed, so results are deterministic (tests rely on this). It runs off the main actor via `@concurrent`.
- `SoundPlayer` (Audio/) synthesizes every effect from sine waves the first time one is needed; the app ships no audio files. Tests construct it with a private `UserDefaults` suite so they never flip the real sound setting.

## Tests

Unit tests use Swift Testing (`@Test`, `#expect`); UI tests use XCTest. The UI tests find controls by accessibility label ("Cat", "Back to pictures", "Show me where", "Color 2, …", "Sound effects"), so changing those labels means updating `ColorByNumbersUITests`.
