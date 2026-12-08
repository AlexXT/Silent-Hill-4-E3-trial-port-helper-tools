# Silent Hill 4 E3 trial — port helper tools

Small tools to run the **Silent Hill 4 E3 trial** (`SLUS_208.73`) from the start of
the game with the `ps2-native-recomp` runtime, and to merge it with the retail
disc where needed.

**No game files are included or downloaded.** You need your own discs:

- E3 trial disc (`SLUS_208.73`)
- retail Silent Hill 4 disc (Japanese `SLKA-25149` was used; other regions may work
  for the archives, matching file names)

## What it does

1. `tools/merge_iso.py` builds a merged disc image from your E3 and retail ISOs.
   The E3 trial is missing ten `X0/X1` AFS archives that the retail disc has
   (sound/movie data); without them the game can hang during sound init.
2. `tools/apply_e3_patches.py` applies three small patches to the generated C++
   of your own recompile, so the E3 opening follows the retail flow:
   - redirect the E3 stage-select target `stage 1 / scene 0x10` to the working
     3LDK prologue scene `stage 1 / scene 2`;
   - prevent the premature HUD flag `0x5E2` in the prologue;
   - suppress the debug selector's post-prologue flag at the new-game handoff.

## Prerequisites

- [ps2-native-recomp](https://github.com/exoteric33/ps2-native-recomp) source tree
- CMake and Ninja, and a C++ toolchain (llvm-mingw was used on Windows)
- Python 3 with `pycdlib` (`pip install pycdlib`)
- Your own E3 and retail disc images

## Steps

1. Get and build ps2-native-recomp:

   ```
   git clone https://github.com/exoteric33/ps2-native-recomp
   cmake -S . -B build/native -G Ninja
   cmake --build build/native
   ```

2. Recompile the E3 trial (see the upstream README and your own game folder; the
   boot ELF is `SLUS_208.73`). This produces `generated/sh4e3/unit_*.cpp`.

3. Apply the opening patches (safe to re-run; it makes a backup):

   ```
   python tools/apply_e3_patches.py --generated path/to/generated/sh4e3
   ```

4. Rebuild, then merge the discs:

   ```
   python tools/merge_iso.py --e3 E3.iso --retail RETAIL.iso --out disc_merged.iso
   ```

5. Copy the built `ps2run.exe` next to the launchers and run
   `launchers/RUN_TEST_MERGED.bat` (or the Vulkan variant).

## Status and notes

See `docs/STATUS.md` for what works and known issues, and `docs/PORTING_NOTES.md`
for the full investigation history (addresses, findings, dead ends).

## Legal

This project contains only original scripts and documentation. It does not
contain, and must not contain, any game data, disc images, executables,
generated code or save states. Use it only with discs you own.
