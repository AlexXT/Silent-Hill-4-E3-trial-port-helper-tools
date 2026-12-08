# Silent Hill 4 E3 - tasks and findings

Persistent notes so nothing is lost between sessions.

## Current status

- Retail SH4 (`SLKA-25149`, Japanese) recompiles and plays fully in the same runtime.
  - Fork: https://github.com/AlexXT/ps2-native-recomp
  - Upstream report: exoteric33/ps2-native-recomp#230
  - Release folder: `H:\sh4ps2-native-release` (`RUN_SILENT_HILL4_RETAIL.bat`)
- E3 trial (`SLUS_208.73`, CRC `731044E3`):
  - Nine-row debug stage menu draws; selector accepts new indices.
  - Overlays load (`O_HOME` confirmed) with the merged disc.
  - Apartment opening cutscene plays at `stage 1 / scene 0x2`, but scripts are mixed.

## Key facts learned

- Menu renderer: `draw_font_title_select` `0x164900` (debug stage select, table `0x341B50`).
  Row loop Y starts `0xE2`, step `0x1C`; cursor is `0x341BA0`.
- Normal new-game flow: `draw_font_level_select` `0x164840`, table `0x3B22E0`
  (`(stage, text_id)`; `0x4B/0x4C/0x4D` = Prison/Forest/Building labels).
  The switch byte at `0x49074D` picks: nonzero -> `0x164840`, zero -> `0x164900`.
- Difficulty menu (Easy/Normal/Hard) in the E3 trial maps to the three demo areas.
- Retail opening runs at `stage 0 / scene 0` (Room prologue, main ELF, no overlay).
  E3 draws only HUD there.
- Retail trace tool: `[retail-stage] stage=%d scene=0x%x` in retail `dispatch.cpp`.
- Overlay loader: `GameOverlaySetStage` `0x183520`, id = stage, table `0x342C70 + id*4`.
- Stage setter: `GameSetNextStage` `0x28F500` -> globals `0x45C520` (stage), `0x45C524` (scene).
- Scene globals: `0x45C514` current scene, `0x45C510` stage copy.
- IOP sound spam root cause is inside `MODSD.IRX` (`msdHeapMalloc: Memory Size Over`),
  not in our allocator. `QueryTotalFreeMemSize` was fixed to return total free.
- Save states use a `PS2STATE` container (compressed RAM); not readable by hand yet.
- E3 ELF has full `.symtab` (~415 3LDK/Room symbols), retail ELF does not.

## Useful E3 symbols (main ELF / 3LDK overlay)

- `0x01EE4850 ev_3ldk0_stage_init`   <- this was the "missing code at 0x1EE4850"
- `0x01EE48F0 ev_3ldk0_stage_main`
- `0x01EE46A0 ev_3ldk0_rl01_wakedemo_get_evdrv`
- `0x01EE4730 ev_3ldk0_rl01_wakedemo_trgchk`
- `0x01EE4750 ev_3ldk0_rl01_wakedemo_init`
- `0x01ED6780 ev_3ldk0_trgchk_mcd_afterprologue`
- `0x01EDBDE0 ev_3ldk0_trgchk_mcd_prologue_only`
- `0x002BC090 g3ldkSceneInit`
- `0x002BC1E0 g3ldkStageMain`
- `0x002BC400 Game3ldkMain`

## Porting plan (option A: retail opening into E3)

1. **Map functions** between ELFs with Ghidra Version Tracking (BSim), seeded by
   E3 symbol anchors. Produce `E3 name/addr -> retail addr`.
2. **Trace the retail opening** from `stage 0 / scene 0` and mark every function
   and data table it touches.
3. **Capture retail entry state** (RAM at the opening): event-flag bytes, active
   `ev3ldk` scripts, player position. Diff against E3 at the same moment.
4. **Port data first**: write the initial flags/script state from a game override
   at scene start. This may fix the mixed scripts by itself.
5. **Port code only if needed**: copy retail function bytes into a free E3 RAM
   block, add the address to `entries.txt`, re-translate, patch the call site.
6. **Verify** with `[globals]`/`[ovl]`/`[step]` logs and F5 states against retail.

## Immediate next experiment

Add a log at `ev_3ldk0_stage_init` (`0x1EE4850`) printing the scene id, then sweep
scene ids in the descriptor to find the one that enters the prologue path.
(The "missing code at 0x1EE4850" happened when the overlay entry was not yet
translated; windowed runs translate it live, headless runs halt.)

## Test launchers

- `RUN_TEST_MENU.bat` - E3 test build (patched), E3 disc.
- `RUN_MERGED_LOG.bat` - E3 test build, merged ISO (`disc_merged.iso`), logs to `play_log.txt`.
- `RUN_RETAIL_TRACE.bat` - retail build with stage/scene trace (`retail_trace.txt`).
- `RUN_SILENT_HILL4_RETAIL.bat` - normal retail play.

## Working folders

- E3 recomp: `H:\ps2-native\ps2-native-recomp`
- Retail recomp: `H:\sh4ps2-native-main`
- Merged ISO: `H:\sh4e3-merged.iso`
- This release/test folder: `H:\sh4e3ps2-native-release`

## Follow-up porting diagnostics (Dec 7, 2026)

- Scene-ID probing was not enough: scenes `0x3` and `0x10` reached the 3LDK overlay but produced grey frames. Do not spend time on further blind scene sweeps.
- Added temporary diagnostics in `generated/sh4e3/unit_006F.cpp`:
  - At the 3LDK stage-main call site (`0x2BC20C`), log stage/scene and `a0-a3` when they change.
  - Dump the E3 `event_flag` global (`0x006E8C10`, 320 bytes; named in E3 ELF symbols) at that point.
  - A loaded E3 F5 state at frame 2335 reports `stage=0`, `stage_copy=1`, `scene=0x2`; stage-main args: `a0=1, a1=0, a2=0x01FFEAE0, a3=0x01FFEAF0`.
  - In that E3 snapshot, only event_flag offsets `0x0BB=0x20`, `0x0BC=0x04`, and `0x0C7=0x08` are nonzero; the other 317 bytes are zero. This is a useful candidate state signature, not yet proven to be the root cause.
- The stage-init caller at `0x2BC004` is likely a one-time entry path; it did not run again when loading the later F5 state. Capture that call on a fresh transition, not by resuming an already-running apartment state.
- Current test binary `H:\sh4e3ps2-native-release\ps2run_test.exe` includes these diagnostics. Normal `ps2run.exe` is untouched.

### Next experiment

Capture the same 320-byte `event_flag` region in retail *after* New Game/Easy has initialized the opening, then compare against the E3 F5 snapshot. Prefer adding a temporary trace to the retail diagnostic build only; do not change the normal retail executable/game. If the addresses do not align between builds, first map the `event_flag` global using Ghidra/version matching. Then inspect the exact functions that set the differing bytes and port only the required new-game initialization/state into E3.
- Retail comparison caveat: a temporary trace read `0x006E8C10` in the retail process at frames 600–3000. That region was zero early, then contained changing non-flag-looking values; therefore the E3 `event_flag` address is **not validated for retail**. Do not compare raw values at that address across builds. The retail diagnostic is temporary and lives only in `runtime/src/dispatch.cpp` / `ps2run_trace.exe`; the normal retail `ps2run.exe` remains unchanged.
- Next mapping step is to locate retail's corresponding event-flag storage by matching E3 code references to `event_flag` (`0x006E8C10`) with the retail equivalent (Ghidra Version Tracking/BSim or matching the accessors), then repeat the state dump at the correctly mapped retail address.

## Ghidra mapping + interactive retail trace (Dec 8, 2026)

### Ghidra project

- Headless project: `C:\Users\lexah\AppData\Local\Temp\opencode\sh4-levels\ghidra\portmap\sh4portmap`
- Auto Version Tracking session: `E3_to_Retail_NoData2` (exact functions/instructions; exact data correlator disabled because differing memory blocks made it fail).
- Session result exported to `C:\Users\lexah\AppData\Local\Temp\opencode\sh4-levels\ghidra\vt_matches.txt`.
- Accepted exact maps include:
  - `EventFlagInit`: E3 `0x0024AB80` -> retail `0x00249C10` (similarity 1.0, confidence 10)
  - `EventFlagCheckMain`: E3 `0x002803F0` -> retail `0x0027F5F0`
  - `EventFlagSetMain`: E3 `0x002805B0` -> retail `0x0027F7B0`
  - `EventFlagCheckFinishMain`: E3 `0x00280750` -> retail `0x0027F950`
  - `GameSetNextStage`: E3 `0x0028F500` -> retail `0x0028E700`
  - `GameOverlaySetStage`: E3 `0x00183520` -> retail `0x00182920`
  - `g3ldkStageMain`: E3 `0x002BC1E0` -> retail `0x002BB3B0`
- E3 ELF identifies `event_flag` at `0x006E8C10`; the mapped retail initializer zeroes `0x140` bytes at retail `0x006E7690`. This is the correct cross-build address map. E3/retail base addresses differ; do not compare the same numeric address blindly.

### Interactive trace

- User manually navigated the retail diagnostic build to New Game -> Easy and the first-person opening, then reported that Henry had not moved yet.
- Trace process is `ps2run_trace.exe` (separate from normal retail executable), with a temporary memory card at `C:\Users\lexah\AppData\Local\Temp\opencode\sh4-levels\retail_trace_card.ps2`.
- Active log: `C:\Users\lexah\AppData\Local\Temp\opencode\sh4-levels\logs\ps2run_2026-12-08_09-46-06.log`.
- Retail event-flag observations at frames 600–1500 were all zero; frames 1800–3600 had only offsets `0xBB=0x20` and `0xC7=0x08`. This matches two of the three flags in the E3 F5 state (`0xBB=0x20`, `0xBC=0x04`, `0xC7=0x08`). The user’s report confirms the run reached the first-person opening, so these are valid opening-state observations.
- The current `ps2run_trace` window was left open at frame limit for the user's session; do not close it without checking with the user.

### Porting implication / next step

- A blanket event-flag copy is not justified: retail opening has `0xBB` and `0xC7` set but not `0xBC` in the observed first-person state, while E3’s saved prologue has all three. This supports investigating `0xBC` specifically, but first determine its meaning and who sets it.
- Use E3 symbol references and the accepted VT matches to inspect the code paths setting/reading event bits `0xBB`, `0xBC`, `0xC7`. Then identify whether E3’s `0xBC` is a demo/post-wake flag that should be cleared for the retail opening flow, or whether the retail opening’s actual entry state is later than frame 3600. Do not patch retail. Test any candidate override only in the E3 build and preserve the original trace/build artifacts.
### Actual retail trace timing correction

- Later inspection of the manually navigated live trace shows the 2 nonzero flags already appeared at frame 1800, not just during a later hypothetical stage. Their values remain stable through frame 3600: `0xBB=0x20`, `0xC7=0x08`, with `0xBC=0`.
- E3’s saved prologue sample is `0xBB=0x20`, `0xBC=0x04`, `0xC7=0x08`. Thus the only mismatch among these sampled bits is byte `0xBC`, bit 2.
- The user reported reaching the first-person view before movement; treat the retail frame 1800–3600 sample as the requested early opening state. The earlier conclusion that the automated menu path had not run was wrong; discard that assumption.
### First successful E3-side flag port (Dec 8, 2026)

- Candidate: clear E3 event flag ID `0x5E2` (`event_flag[0xBC]`, bit 2) when the 3LDK stage-main sees `scene == 2`.
- Source: retail first-person opening trace has `event_flag` offsets `0xBB=0x20`, `0xC7=0x08` and does **not** set `0xBC`; E3 F5 prologue state has `0xBB=0x20`, `0xBC=0x04`, `0xC7=0x08`. `0x5E2` is present in E3's `all_flags` debug jump tables (`jump_e3_mz/fr/bd`), so this is a plausible demo-only startup flag.
- Patch location: `generated/sh4e3/unit_006F.cpp`, at the `g3ldkStageMain` hook near `L_002BC1F0`:
  `if (scene == 2u) st8(0x006E8CCCu, static_cast<std::uint8_t>(ld8(0x006E8CCCu) & ~0x04u));`
- Verified with the same F5 state `quick_2026-12-07_18-37-08_f002335.state` and merged disc:
  - Baseline: `frames_baseline5e2/frame_02360.png` shows the apartment room with HUD (health bar + ammo).
  - Patched: `frames_clear5e2/frame_02360.png` shows the same room **without HUD**.
  - The world image is byte-equivalent except the HUD region; diff bbox `(59,79)-(632,161)` only.
- This is not a full fix: it only aligns one startup flag. The E3 intro still needs the retail-style stage/scene flow, and other demo flags may remain. Do not treat this as complete; the next step is to test the patched build through the real E3 menu flow and check whether the prologue becomes clean, not merely HUD-free.
### Grey screen from difficulty menu is not the flag patch (Dec 8, 2026)

- User pressed Easy in the normal difficulty menu with `RUN_TEST_MENU.bat` (original E3 disc) and `RUN_TEST_MERGED.bat` (merged disc); both grey/black.
- Log `ps2run_2026-12-08_10-03-50.log` shows:
  `[menu2] draw_font_level_select reached`, then `[nextstage] stage=1 scene=0x2`, `[nextstage] stage=0 scene=0x1`, `[sel] E3StageSelect idx=4`, `[nextstage] stage=1 scene=0x10`, `[ovl] GameOverlaySetStage id=1`, `[3ldk-init-call] stage=0 scene=0x0 a0=00000004 a1=0000001F ...`, then unmapped reads at `0xF001F20C..` from pc `0x001BF500/0x001BF530`.
- VT mapping identifies `pc 0x1BF4E0` as `GameFileLoadScene` (retail `0x1BE750`), calling `StageFileTable()` and walking `file_tbl[stage][scene]`. E3's `file_tbl[1]` entry 12 is the sentinel `0xfffffff`, then invalid `0xF000F20C`; this is a stale/out-of-range scene file table, explaining the grey frame.
- Therefore the Easy/new-game path in the E3 trial is still unusable. The only clean prologue reproduction remains loading the user's F5 state at `stage_copy=1, scene=2`. The `0xBC` flag clear only removed HUD on that path; do not claim a full new-game fix.
### SUCCESS: retail-style opening works in E3 (Dec 8, 2026)

- User confirmed after pressing Easy in `RUN_TEST_MERGED.bat`: "prologue works as it should! And post-prologue Henry wakes up and everything as in retail".
- Working patch set (all in generated C++):
  1. `generated/sh4e3/unit_0063.cpp` at `L_0028F500` (`GameSetNextStage`): redirect `stage=1 scene=0x10` -> `stage=1 scene=0x2` (the working 3LDK prologue scene). Log line now includes `ra`.
  2. `generated/sh4e3/unit_006F.cpp` at `g3ldkStageMain` (`L_002BC1F0` area): when `scene == 2`, clear event flag byte `0xBC` bit 2 (`event_flag` ID `0x5E2`, retail opening does not set it). Removes premature HUD.
  3. `generated/sh4e3/unit_001A.cpp` at `L_0016AD04` (after descriptor resolution in `E3StageSelect`, before the debug item grants): set `DAT_0045C528 = 0` and clear `0x5E2`. This suppresses the debug selector's "start with weapons/items" state and the post-prologue flag.
- Working test exe: `H:\sh4e3ps2-native-release\ps2run_test.exe` (built 2026-12-08 10:22).
- Test launcher: `H:\sh4e3ps2-native-release\RUN_TEST_MERGED.bat` (uses `disc_merged.iso`).
- Note: `unit_001A.cpp` also contains an earlier experimental descriptor override at `L_0016AB40` keyed on `0x39D904`; it appears to be inert in this path but should be cleaned up in a follow-up. Do not remove it without retesting.
- Next tasks: commit/preserve this exact source set, verify other difficulties, then continue with remaining areas/menus. The retail build is untouched.
### Revert of full flag clear (Dec 8, 2026)

- Clearing the entire 0x140-byte event-flag array at `L_0016AD04` caused the prologue/post-prologue mixing to return. Reverted to the working version: clear only `DAT_0045C528=0` and bit `0x5E2` at byte `0xBC`, plus the `GameSetNextStage` redirect and the same clear at `g3ldkStageMain` scene 2.
- Wall transparency artifact (user screenshot) appeared in the working build at a kitchen doorway. Cause is likely a demo flag among the ~100 set by `E3StageSelect` jump tables (flags `0x5DD`..`0x2BD`, incl. `0x5E0/5E1/5E3`), NOT the texture data. Full zeroing is not viable; need targeted flag identification.
- Current test exe hash: `5EEE1F2C...` (differs from first success `B40D8D7C...` only by added `[nextstage] ra=` logging; behavior should match).
### IMPORTANT correction: wall artifact is not an event-flag problem

- Re-read the two user-made states at the transparent wall (`quick_2026-12-08_10-48-09/10...`): loading them shows scene=1 and `[e3-event-state]` ALL ZERO.
- Known-good prologue F5 state shows scene=2 and a few bits set (0BB=20,0BC=04,0C7=08).
- Because the bad state's flags are already zero, further flag clearing cannot fix the wall. Previous attempts to clear 0xBB bits, 0xBC byte, or all 0x140 bytes were wrong directions.
- The wall issue is a scene-1 (post-wake) geometry/scene-object state in the E3 trial, not a renderer bug and not a debug flag.
- Opening fix remains valid and confirmed by the user: prologue works as retail, no weapons, Henry wakes up correctly.
- Next investigation should target scene-object data at 0x01E5700..0x01EEB00 and GameMapsetGet3ldkScene, comparing scene 1 vs scene 2 init, NOT flags.
### Wall artifact: scene-id force test (Dec 8, 2026)

- Added a temporary `E3_FORCE_SCENE` env var to runtime `dispatch.cpp` and loaded the bad wall state (`quick_2026-12-08_10-48-10_f002382.state`) with scene forced from 1 to 2.
- Log confirmed `[globals] ... scene=0x2` and `[3ldk-stage-main] ... scene=0x2`, but the captured frame still showed the wall missing.
- Therefore neither event flags nor the scene id can restore the wall once the bad state is loaded. The missing wall geometry is established during scene construction on the new-game path and is already baked into the saved state.
- Runtime env hook removed; known-good E3 opening patch restored. The wall must be addressed by comparing scene-object construction between the good saved prologue and the new-game path, not by flags/GPU/scene-id.
### FINAL: wall artifact is in retail too (Dec 8, 2026)

- User compared the same kitchen doorway in the Japanese retail build (`RUN_SILENT_HILL4_RETAIL.bat`): the wall section is missing there too (screenshot provided).
- Therefore the transparent wall is an original-game 3LDK geometry/culling quirk, NOT caused by the E3 opening patches, NOT a GPU/backend bug, and NOT fixable by event flags.
- No further work should be done on the wall. The E3 opening port is complete: prologue -> wake-up, no weapons, matching retail behavior.
- Final E3 test build: H:\sh4e3ps2-native-release\ps2run_test.exe (hash 729F74A6DCBE1BAD7710748BD2761A9EDA211343841C3DC3FA3A0DDD3712B1BE).
- Launcher: H:\sh4e3ps2-native-release\RUN_TEST_MERGED.bat (merged disc, no frame limit).
- Mixed/misleading variants were removed. Retail build untouched.
### Save/load system in the E3 build (Dec 8, 2026)

- User reported the in-game journal does nothing (no action on it as in retail).
- Checked the E3 ELF symbols and generated code: the save/load backend IS present and translated:
  - `sfMcSaveMainSub` (0x2DD070), `sfMcSaveCreate` (0x2DD0F0), `sfMcSaveOverwrite` (0x2DD710), `sfMcLoad` (0x2DC9B0), `sfNMcGetIdlePort` (0x2DDE40) — all called from unit_0070/0071/0077.
  - Pause-menu save UI: `pausefunc_save_init` (0x275BE0) and `pausefunc_save_exec` (0x275C60) — both called from unit_005D.cpp.
  - Pause flow: `GamePauseEnter` (0x15EA30), `GamePauseMain` (0x15EB60), `GameSetModePause` (0x15DD10) — called from unit_0017/0068.
  - Memo/journal viewer: `memo_Init`, `memo_MenuInit`, `memo_Select`, `memo_Exec` — called from unit_001F.cpp; `miscMemoMain`/`miscMemoInit` have no direct refs (may be indirect or unreached).
- In SH4 the journal (memo) is a document/notes viewer, NOT the save interface. Saving is in the pause menu (Start), which has a Save entry calling the above functions.
- Conclusion: the save/load system exists in the E3 build's code, but the trial likely has no reachable/working UI entry point for it (title menu goes to debug stage-select; pause-menu Save may be disabled). Save states are the practical workaround.
### Journal (save point) object in the E3 room (Dec 8, 2026)

- User clarified: the journal is an object lying on the table in the room; in retail, pressing action on it opens the save menu. In E3 it is present but cannot be activated.
- Checked generated code references to the save functions:
  - `pausefunc_save_init` (0x275BE0) and `pausefunc_save_exec` (0x275C60) are referenced ONLY from unit_005D.cpp (the pause menu).
  - Memory-card backend (`sfMcSaveMainSub` 0x2DD070, `sfMcLoad` 0x2DC9B0) referenced from unit_0070/0077.
  - No generated reference to the save functions from any 3LDK room-object/event unit.
- Conclusion: the E3 build has the save backend and pause-menu save UI, but the journal object on the table has NO interaction wired to them. The object is set dressing in the trial; its activation script/action handler was removed or never hooked up. This is why pressing action on it does nothing.
- Save states (F5/F9) remain the only working save method in the E3 build.
### Pause menu in E3 (Dec 8, 2026)

- User confirmed: in the E3 build the pause menu shows only a static "PAUSE"; there is no Options menu and no Save/Load entries.
- Generated code in unit_005D.cpp implements a full pause menu with selection-based branches:
  - value 0 -> branch at L_00275F38 calls `pausefunc_save_init` (0x275BE0)
  - value 1 -> branch at L_00275F70
  - value 2 -> branch at L_00275F98 calls `pausefunc_save_exec` (0x275C60)
- So the E3 build has the complete pause-menu code and save/load backend, but the menu never reaches these branches in normal play (only the static PAUSE screen is drawn). This is consistent with an early beta where Save/Load/Options were not yet exposed, while the code was compiled in.
- Save states (F5/F9) remain the only usable save method in the E3 build.
### Save menu experiment: closed (Dec 8, 2026)

- Pause state machine (unit_0017.cpp, table 0x3AE8C0) has states for PAUSE draw, memo/map (miscMapMemoMain), item menu, and options (miscOptionMain).
- `ev3ldkSaveExecEnding` (0x275EE0) drives the save UI (calls pausefunc_save_init/exec) and is called from the pause flow, but the call site at L_0015DB90 is dead code: L_0015DB88 jumps over it unconditionally.
- One-try experiment: patched the jump to fall through. Result: pause still shows only "PAUSE"; no save UI appeared.
- Decision: stop here. F5/F9 save states are the supported method. The save/load UI is not exposed in the E3 beta.
