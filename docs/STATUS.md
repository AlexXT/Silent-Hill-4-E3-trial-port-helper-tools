# Silent Hill 4 — native PC builds

## What works

The **patched E3 build** (SLUS-208.73) can be played from the start:
New Game → Easy gives the prologue, Henry wakes up, and the post-prologue
follows, with the correct starting inventory. This matches the retail opening.

Use one of these launchers in this folder:

- `RUN_TEST_MERGED.bat` — default (Direct3D 12)
- `RUN_TEST_MERGED_VULKAN.bat` — Vulkan renderer

Both use `disc_merged.iso` (E3 disc + retail audio archives). They have no frame
limit; close the window when done.

## Known issues

- A wall section near the apartment kitchen doorway is rendered transparent,
  but **only during the prologue**. PCSX2 shows it solid, so this is a renderer
  bug in this recompiler, not the game. It appears on both Direct3D 12 and
  Vulkan and in both the software and hardware draw paths. It does not block
  playing through the opening.
- The E3 trial has no Options menu and no save/load system with the in-game
  journal. Use F5 quick-saves / F9 quick-loads (save states) instead.

## Playtest notes

- Beyond the prologue the game plays as retail. It is not yet clear what changed
  between the E3 beta and the Japanese retail release in the game itself.

Investigation notes, addresses, and the full history are in `TASKS.md`.

The Japanese retail build in `H:\sh4ps2-native-release` is unchanged.
