#!/usr/bin/env python3
"""Apply the Silent Hill 4 E3 opening patches to locally generated C++.

These are small hooks added on top of YOUR OWN recompiled output (produced from
your own disc by ps2-native-recomp). Nothing generated is shipped with this
script. Each patch is anchor-based and idempotent: running it twice does nothing
the second time, and a .bak copy is kept before the first change.

Patches:
  1. unit_0063.cpp, GameSetNextStage: redirect stage 1 / scene 0x10 (the E3
     debug selector target that hits an out-of-range file table) to
     stage 1 / scene 2, the working 3LDK prologue scene.
  2. unit_001A.cpp, new-game handoff: clear event flag 0x5E2, which the E3
     debug selector sets and retail does not (premature HUD / post-prologue flag).
  3. unit_006F.cpp, g3ldkStageMain: same 0x5E2 clear when the 3LDK scene starts.

Usage:
    python apply_e3_patches.py --generated path/to/generated/sh4e3
"""
import argparse
import shutil
import sys
from pathlib import Path

PATCHES = [
    {
        "file": "unit_0063.cpp",
        "name": "redirect E3 selector to 3LDK prologue scene",
        "marker": "[nextstage-redirect]",
        "anchor": "L_0028F500:\n",
        "insert_after": True,
        "insert": (
            '    if (c.r[4].w[0] == 1u && c.r[5].w[0] == 0x10u) '
            '{ c.r[4].w[0] = 1u; c.r[5].w[0] = 0x2u; '
            'std::fprintf(stderr, "[nextstage-redirect] stage=1 scene=0x2\\n"); }\n'
        ),
        "needs_cstdio": True,
    },
    {
        "file": "unit_001A.cpp",
        "name": "clear flag 0x5E2 at the new-game handoff",
        "marker": "ld8(0x006E8CBCu) & ~0x04u",
        "anchor": "L_0016AD04:\n",
        "insert_after": True,
        "insert": (
            "    st8(0x006E8CBCu, static_cast<std::uint8_t>(ld8(0x006E8CBCu) & ~0x04u));\n"
        ),
        "needs_cstdio": False,
    },
    {
        "file": "unit_006F.cpp",
        "name": "clear flag 0x5E2 when 3LDK scene 2 starts",
        "marker": "ld8(0x006E8CCCu) & ~0x04u",
        "anchor": "call(c, 0x01EE4850u",
        "insert_after": False,
        "insert": (
            "    if (ld32(0x0045C514u) == 2u) "
            "st8(0x006E8CCCu, static_cast<std::uint8_t>(ld8(0x006E8CCCu) & ~0x04u));\n"
        ),
        "needs_cstdio": False,
    },
]


def ensure_cstdio(text):
    if "#include <cstdio>" in text:
        return text
    return text.replace('#include "units.hpp"\n', '#include "units.hpp"\n#include <cstdio>\n', 1)


def apply_one(root, patch):
    path = root / patch["file"]
    if not path.exists():
        return f"MISSING {path}"
    text = path.read_text(encoding="utf-8", errors="surrogateescape")
    if patch["marker"] in text:
        return f"already applied: {patch['file']}"
    idx = text.find(patch["anchor"])
    if idx < 0:
        return (f"ANCHOR NOT FOUND in {patch['file']} ({patch['anchor']!r}). "
                "The generated code may come from a different recompiler version.")
    bak = path.with_suffix(path.suffix + ".bak")
    if not bak.exists():
        shutil.copy2(path, bak)
    if patch["insert_after"]:
        idx += len(patch["anchor"])
    text = text[:idx] + patch["insert"] + text[idx:]
    if patch["needs_cstdio"]:
        text = ensure_cstdio(text)
    path.write_text(text, encoding="utf-8", errors="surrogateescape")
    return f"applied: {patch['file']} - {patch['name']}"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--generated", required=True, help="path to generated/sh4e3")
    args = ap.parse_args()
    root = Path(args.generated)
    if not root.is_dir():
        sys.exit(f"not a directory: {root}")
    failed = False
    for patch in PATCHES:
        result = apply_one(root, patch)
        print(result)
        if result.startswith(("ANCHOR", "MISSING")):
            failed = True
    if failed:
        sys.exit("one or more patches could not be applied; see above")
    print("done. Rebuild the runtime now.")


if __name__ == "__main__":
    main()
