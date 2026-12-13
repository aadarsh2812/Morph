import argparse
from pathlib import Path

parser = argparse.ArgumentParser(description="Patch the CP8D metal2 LEF spacing")
parser.add_argument("input", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
src = args.input
dst = args.output
spacing = "1.5"
text = src.read_text()
lines = text.splitlines()
in_m2 = False
for i, line in enumerate(lines):
    if line.strip().startswith("LAYER metal2"):
        in_m2 = True
    elif in_m2 and line.strip().startswith("LAYER "):
        in_m2 = False
    if in_m2 and line.strip().startswith("SPACING"):
        lines[i] = f"  SPACING\t{spacing} ;"
        break
else:
    raise SystemExit("could not find metal2 SPACING")
dst.write_text("\n".join(lines) + "\n")
print(f"wrote {dst} with metal2 SPACING {spacing}")
