#!/usr/bin/env python3
"""Build a merged Silent Hill 4 disc image from your own E3 and retail ISOs.

The E3 trial lacks ten X0/X1 AFS archives that the retail disc has (sound and
movie data). This copies every E3 file unchanged and adds the retail archives
that E3 is missing. No game data is included with this script; you must supply
your own disc images.

Usage:
    python merge_iso.py --e3 E3.iso --retail RETAIL.iso --out disc_merged.iso [--dry-run]

Requires pycdlib (pip install pycdlib).
"""
import argparse
import io
import sys

try:
    import pycdlib
except ImportError:
    sys.exit("pycdlib is required: pip install pycdlib")


def walk_files(iso):
    """Return {iso_path: size} for every file in the image."""
    out = {}
    for root, _dirs, files in iso.walk(iso_path="/"):
        for name in files:
            full = root.rstrip("/") + "/" + name
            out[full] = iso.get_record(iso_path=full).get_data_length()
    return out


def walk_dirs(iso):
    out = []
    for root, _dirs, _files in iso.walk(iso_path="/"):
        if root != "/":
            out.append(root)
    return out


def copy_file(src_iso, dst_iso, path):
    """Stream one file from src to dst without holding it all in memory."""
    rec = src_iso.get_record(iso_path=path)
    length = rec.get_data_length()
    buf = io.BytesIO()
    src_iso.get_file_from_iso_fp(buf, iso_path=path)
    buf.seek(0)
    dst_iso.add_fp(buf, length, iso_path=path)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--e3", required=True, help="E3 trial ISO")
    ap.add_argument("--retail", required=True, help="retail ISO")
    ap.add_argument("--out", required=True, help="merged ISO to write")
    ap.add_argument("--dry-run", action="store_true", help="only list what would be added")
    args = ap.parse_args()

    e3 = pycdlib.PyCdlib()
    e3.open(args.e3)
    retail = pycdlib.PyCdlib()
    retail.open(args.retail)

    e3_files = walk_files(e3)
    retail_files = walk_files(retail)

    # Retail archives that the E3 trial does not have.
    extra = [p for p in sorted(retail_files) if p not in e3_files
             and (p.startswith("/X0/") or p.startswith("/X1/"))]

    print(f"E3 files: {len(e3_files)}, retail files: {len(retail_files)}")
    print("retail X0/X1 archives to add:")
    for p in extra:
        print(f"  + {p} ({retail_files[p]} bytes)")
    if not extra:
        print("  (none - already merged?)")

    if args.dry_run:
        e3.close()
        retail.close()
        return

    out = pycdlib.PyCdlib()
    new_iso = getattr(out, "new_iso9660", None) or out.new  # pycdlib >=1.22 renamed it
    new_iso(interchange_level=3)

    dirs = sorted(walk_dirs(e3), key=lambda d: (d.count("/"), d))
    for d in dirs:
        out.add_directory(iso_path=d)

    for i, path in enumerate(sorted(e3_files), 1):
        copy_file(e3, out, path)
        if i % 10 == 0:
            print(f"  copied E3 {i}/{len(e3_files)}")

    for path in extra:
        copy_file(retail, out, path)
        print(f"  added retail {path}")

    out.write(args.out)
    out.close()
    e3.close()
    retail.close()
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
