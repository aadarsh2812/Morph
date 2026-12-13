#!/usr/bin/env python3
"""padmap.py — single source of truth for the morph_top 3 mm pad frame.

The frame is the SCL CP8D `frame3mmx3mm.gds`:
  - 24 signal slots + 4 power slots (28 instances + logo)
  - default signal population alternates ASPAD00 / SPAD00
  - power pads: 2 x PVDD01 + 2 x PVSS01

morph_top uses five signal pads:
  B1  CS_N     SPAD00  in   OUT1 -> CS_N       (PAD1,  bottom)
  B3  RESET_N  IPSH00  in   OUT1 -> RESET_N    (PAD3,  bottom, Schmitt)
  B5  SCLK     IPSH00  in   OUT1 -> SCLK       (PAD5,  bottom, Schmitt)
  R1  MOSI     SPAD00  in   OUT1 -> MOSI       (PAD8,  right)
  R4  MISO     OTPD01  out  IN1  -> MISO       (PAD10, right)

NOTE: IPSH00 is used for SCLK/RESET_N to prevent double-clocking on slow/noisy
edges. The IPSH00 LVS mismatch must be reported to SCL as a PDK issue; do not
revert to SPAD00 to avoid it.

All 19 unused signal slots keep the frame's default input pad and are tied to
GROUND in the chip netlist. Their core-side pins are exposed as PADn /
PADn_OUT top-level ports in the chip CDL and are tied to GROUND.

Coordinates are the frame GDS instance origins in micrometres. Unlike the
4 mm frame, the 3 mm frame numbers its top pads right-to-left and its left
pads top-to-bottom, so the mapping is given explicitly below rather than by
an arithmetic pitch formula.
"""

from __future__ import annotations

from typing import Dict, List, Optional

SIDES = ("bottom", "right", "top", "left")
SIDE_LETTER = {"bottom": "B", "right": "R", "top": "T", "left": "L"}

# (x_um, y_um, default_cell, pad_number_or_None)
# pad_number is the frame's PADn label; power slots have no PADn label.
_SLOT_DATA: Dict[str, List[tuple[float, float, str, Optional[int]]]] = {
    "bottom": [
        (350.95, 304.90, "ASPAD00", 1),
        (700.95, 304.90, "SPAD00", 2),
        (1050.95, 304.90, "ASPAD00", 3),
        (1400.95, 304.90, "SPAD00", 4),
        (1750.95, 304.90, "ASPAD00", 5),
        (2100.95, 304.90, "SPAD00", 6),
        (2450.95, 304.90, "ASPAD00", 7),
    ],
    "right": [
        (2695.10, 350.95, "SPAD00", 8),
        (2695.10, 700.95, "ASPAD00", 9),
        (2695.10, 1050.00, "PVSS01", None),
        (2695.10, 1400.95, "SPAD00", 10),
        (2695.10, 1901.20, "PVDD01", None),
        (2695.10, 2305.80, "ASPAD00", 11),
        (2695.10, 2655.80, "SPAD00", 12),
    ],
    "top": [
        # Left-to-right slot order; the frame labels run PAD19 -> PAD13.
        (350.95, 2695.10, "ASPAD00", 19),
        (700.95, 2695.10, "SPAD00", 18),
        (1050.95, 2695.10, "ASPAD00", 17),
        (1400.95, 2695.10, "SPAD00", 16),
        (1750.95, 2695.10, "ASPAD00", 15),
        (2100.95, 2695.10, "SPAD00", 14),
        (2450.95, 2695.10, "ASPAD00", 13),
    ],
    "left": [
        # Bottom-to-top slot order; the frame labels run PAD24 -> PAD20.
        (304.90, 350.95, "SPAD00", 24),
        (304.90, 700.95, "ASPAD00", 23),
        (304.90, 1050.00, "PVDD01", None),
        (304.90, 1400.95, "SPAD00", 22),
        (304.90, 1901.20, "PVSS01", None),
        (304.90, 2305.80, "ASPAD00", 21),
        (304.90, 2655.80, "SPAD00", 20),
    ],
}

DEFAULT_CELLS: Dict[str, List[str]] = {
    side: [cell for _, _, cell, _ in data] for side, data in _SLOT_DATA.items()
}
POWER_CELLS = {"PVDD01", "PVSS01"}

# CDL subcircuit pin order, from technology/padframe/db/Padframe_database/klayout/lvs_cdl.
CDL_PINS: Dict[str, List[str]] = {
    "SPAD00":  ["GROUND", "PADIN", "OUT1", "VDD"],
    "ASPAD00": ["GROUND", "PADIN", "VDD"],
    "IPSH00":  ["GROUND", "PADIN", "VDD", "OUT1"],
    "OTPD01":  ["GROUND", "PAD", "VDD", "IN1"],
    "PVDD01":  ["VDD", "GROUND"],
    "PVSS01":  ["GROUND", "VDD"],
}

# (side, n) -> assignment. n is the zero-based slot index on that side.
ASSIGNMENTS = {
    ("bottom", 0): {
        "signal": "CS_N", "cell": "SPAD00", "direction": "in",
        "core_pin": "OUT1", "core_port": "CS_N",
    },
    ("bottom", 2): {
        "signal": "RESET_N", "cell": "IPSH00", "direction": "in",
        "core_pin": "OUT1", "core_port": "RESET_N",
    },
    ("bottom", 4): {
        "signal": "SCLK", "cell": "IPSH00", "direction": "in",
        "core_pin": "OUT1", "core_port": "SCLK",
    },
    ("right", 0): {
        "signal": "MOSI", "cell": "SPAD00", "direction": "in",
        "core_pin": "OUT1", "core_port": "MOSI",
    },
    ("right", 3): {
        "signal": "MISO", "cell": "OTPD01", "direction": "out",
        "core_pin": "IN1", "core_port": "MISO",
    },
}

CORE_PORTS = ["SCLK", "CS_N", "MOSI", "MISO", "RESET_N"]


def slot_name(side: str, n: int) -> str:
    return f"{SIDE_LETTER[side]}{n + 1}"


def frame_signal_number(side: str, n: int) -> int:
    """Return the frame's PADn number for a signal slot."""
    pad_no = _SLOT_DATA[side][n][3]
    if pad_no is None:
        raise ValueError(f"{slot_name(side, n)} is a power slot, not PADn")
    return pad_no


def slot_xy(side: str, n: int, cell: str | None = None) -> tuple[float, float]:
    """Origin of the frame instance in micrometres."""
    x, y, _, _ = _SLOT_DATA[side][n]
    return x, y


def all_slots() -> List[dict]:
    """Return all 28 frame slots with assignment metadata."""
    slots: List[dict] = []
    for side in SIDES:
        for n, (x, y, default, pad_no) in enumerate(_SLOT_DATA[side]):
            item = {
                "slot": slot_name(side, n),
                "side": side,
                "n": n,
                "x_um": x,
                "y_um": y,
                "pad_number": pad_no,
                "default_cell": default,
                "cell": default,
                "kind": "power" if default in POWER_CELLS else "signal",
                "used": False,
                "signal": None,
                "direction": None,
                "core_pin": None,
                "core_port": None,
                "tie": None,
            }
            if item["kind"] == "signal":
                if (side, n) in ASSIGNMENTS:
                    item.update(ASSIGNMENTS[(side, n)])
                    item["used"] = True
                else:
                    item["tie"] = "GROUND"  # unused pads tied to ground
            slots.append(item)
    return slots


def used_slots() -> List[dict]:
    return [s for s in all_slots() if s["used"]]


def unused_signal_slots() -> List[dict]:
    return [s for s in all_slots() if s["kind"] == "signal" and not s["used"]]


def power_slots() -> List[dict]:
    return [s for s in all_slots() if s["kind"] == "power"]


if __name__ == "__main__":
    slots = all_slots()
    print(f"total slots: {len(slots)}")
    print(f"used signal: {len(used_slots())}")
    print(f"unused signal: {len(unused_signal_slots())}")
    print(f"power: {len(power_slots())}")
    for s in slots:
        if s["used"]:
            print(
                f"{s['slot']:>3} n={s['n']} ({s['x_um']:.2f},{s['y_um']:.2f}) "
                f"PAD{s['pad_number']:<2} {s['cell']:8} {s['signal']:8} {s['direction']:3} "
                f"{s['core_pin']} -> {s['core_port']}"
            )
