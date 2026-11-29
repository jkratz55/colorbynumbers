#!/bin/zsh
# Builds and runs the picture tool (see Tools/PictureTool/main.swift).
#
#   Tools/picture-tool.sh sheet ColorByNumbers/Resources/Puzzles sheet.png
#   Tools/picture-tool.sh photo ~/Pictures/dog.jpg dog.png
#   Tools/picture-tool.sh convert dog.png puzzle-dog.json dog "Dog" animals 56 20
#
# The tool is compiled together with the app's own model, rendering and photo
# conversion code, so what it shows is what the app will show.

set -e
root="${0:A:h:h}"
build="${TMPDIR:-/tmp}/color-by-numbers-picture-tool"
mkdir -p "$build"

sources=(
  "$root/Tools/PictureTool/main.swift"
  "$root/ColorByNumbers/Models/RGBColor.swift"
  "$root/ColorByNumbers/Models/Puzzle.swift"
  "$root/ColorByNumbers/Library/PuzzleFile.swift"
  "$root/ColorByNumbers/Board/PuzzleRenderer.swift"
  "$root/ColorByNumbers/Import/ImageQuantizer.swift"
)

# Rebuild only when a source file is newer than the binary.
binary="$build/picture-tool"
needs_build=0
[[ -x "$binary" ]] || needs_build=1
for source in $sources; do
  [[ "$source" -nt "$binary" ]] && needs_build=1
done
if (( needs_build )); then
  xcrun --sdk macosx swiftc -O -o "$binary" $sources
fi

exec "$binary" "$@"
