import pya
import os

GDS = "src/scl_cp8d/libs.ref/digital_cp8d/gds/std_cells_cp8d.gds"
OUT = "syn/libpatch/poly_obs.txt"
os.makedirs(os.path.dirname(OUT), exist_ok=True)

ly = pya.Layout()
ly.read(GDS)
poly_li = ly.find_layer(4, 0)
assert poly_li is not None

lines = []
for c in ly.each_cell():
    reg = pya.Region(c.shapes(poly_li))
    if reg.is_empty():
        continue
    # Expand by 1.0 um so the router cannot place an M2/M1 via whose
    # enclosure lands within the 9.4.1 via-to-poly keepout.
    grown = reg.size(1000)
    convex = grown.decompose_convex_to_region()
    polys = []
    for p in convex.each():
        pts = []
        for pt in p.each_point_hull():
            pts.append(f"{pt.x} {pt.y}")
        if len(pts) >= 3:
            polys.append(" ".join(pts))
    if polys:
        lines.append(f"CELL {c.name}")
        for p in polys:
            lines.append(f"POLY {p}")
        lines.append("ENDCELL")

with open(OUT, "w") as fh:
    fh.write("\n".join(lines) + "\n")
print(f"wrote {OUT}: {len(lines)} lines, {sum(1 for l in lines if l.startswith('CELL '))} cells")
