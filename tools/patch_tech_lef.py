from pathlib import Path

src = Path("src/tech_cp8d.lef")
dst = Path("src/tech_cp8d_patched.lef")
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
