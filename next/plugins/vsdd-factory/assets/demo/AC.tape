# VHS Demo Tape — vsdd-factory (one acceptance criterion)
# Recorded by the demo-recorder method; one .tape per AC.
#
# Placeholders, filled by the method when it copies this file:
#   {story}    the story id (a directory under the media path)
#   {k}        the acceptance criterion number
#   {binary}   the program the demo requires
#   {command}  the command the AC demonstrates
#   {expected} the pattern the final frame must show
#
# Output: .factory/local/media/{story}/AC-{k}.gif
#
# Best practices:
# - ALWAYS use Wait+Line instead of Sleep for command completion
# - ALWAYS use Hide/Show for setup commands (build, cd, clear)
# - ALWAYS use Require to verify dependencies before recording
# - Keep recordings under 15 seconds — focus on the AC, not setup
# - Use TypingSpeed 50ms for readability (not instant, not slow)
# - Terminal is 1200x600 for consistent rendering

# === Output ===
Output .factory/local/media/{story}/AC-{k}.gif

# === Dependency check ===
Require {binary}

# === Visual settings (do not modify — factory standard) ===
Set Shell "sh"
# Requires a monospace Nerd Font. Preferred: JetBrains Mono, FiraCode Nerd Font Mono, Menlo.
# VHS does NOT support fallback lists — set ONE installed font.
# Check available fonts: fc-list | grep -i mono
Set FontFamily "FiraCode Nerd Font Mono"
Set FontSize 20
Set Width 1200
Set Height 600
Set Theme "Catppuccin Mocha"
Set WindowBar Colorful
Set BorderRadius 8
Set Padding 20
Set Framerate 30
Set TypingSpeed 50ms

# === Hidden setup ===
# Everything between Hide/Show is executed but NOT recorded.
# Self-locate from wherever vhs is invoked: inside a story worktree this
# resolves to the worktree root; after merge it resolves to the repo root.
Hide
Type "cd $(git rev-parse --show-toplevel)"
Enter
Wait+Line /\$/

Type "clear"
Enter
Wait+Line /\$/
Show

# === Demo: AC-{k} ===
Type "{command}"
Enter
Wait+Line /{expected}/

# === Hold the final frame ===
Sleep 2s
