#!/usr/bin/env python3
"""Add silicon number text mark at bottom-left corner of chip GDS.

Run via KLayout:
    klayout -b -zz -r tools/add_silicon_text.py

Requires SILICON_NO env var (default OS0001).
"""

import os
import sys
import pya

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GDS_IN = os.path.join(PROJECT_ROOT, "padframe", "morph_top_chip.gds")
GDS_OUT = os.path.join(PROJECT_ROOT, "padframe", "morph_top_chip.gds")

SILICON_NO = os.environ.get("SILICON_NO", "OS0001")

# SCL CP8D: text layer for annotation marks (check PDK)
# Common: layer 10/7 (pin labels), or dedicated text layer
# Using layer 10/7 for now (same as pin labels)
TEXT_LAYER = 10
TEXT_DTYPE = 7

# Position: bottom-left corner with small margin
MARGIN_UM = 10.0  # 10 um margin from corner

ly = pya.Layout()
ly.read(GDS_IN)
top = ly.top_cell()
dbu = ly.dbu
bb = top.bbox()

# Bottom-left in DBU
x0 = int((bb.left * dbu + MARGIN_UM) / dbu)
y0 = int((bb.bottom * dbu + MARGIN_UM) / dbu)

# Create text
text = pya.Text(SILICON_NO, x0, y0)
text.text_size = int(20.0 / dbu)  # 20 um text height
text.font = 0  # default font

# Insert on text layer
li = ly.layer(TEXT_LAYER, TEXT_DTYPE)
if li < 0:
    li = ly.insert_layer(pya.LayerInfo(TEXT_LAYER, TEXT_DTYPE))

top.shapes(li).insert(text)
print(f"Added silicon number text '{SILICON_NO}' at ({x0*dbu:.3f}, {y0*dbu:.3f}) um on layer {TEXT_LAYER}/{TEXT_DTYPE}")

ly.write(GDS_OUT)
print(f"Wrote updated GDS to {GDS_OUT}")
