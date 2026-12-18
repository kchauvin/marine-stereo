#!/usr/bin/env python3
"""
Clean KiCad 7.0 (version 20230121 / sym 20220914) programmatic symbol &
hierarchical schematic generator for Open Marine Stereo V1.
"""

from __future__ import annotations
import math
import re
import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


LIB_NAME = "marine_stereo_lib"
PROJECT_NAME = "marine_stereo_v1"
ROOT_NS = uuid.UUID("7f3b6100-1176-4000-a000-000000000001")


def det_uuid(key: str) -> str:
    return str(uuid.uuid5(ROOT_NS, key))


def esc(s: str) -> str:
    return str(s).replace("\\", "\\\\").replace('"', '\\"')


def fmt(n: float) -> str:
    v = round(float(n), 4)
    if abs(v) < 1e-6:
        v = 0.0
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return s if s != "-0" else "0"


@dataclass
class PinDef:
    number: str
    name: str
    ptype: str  # passive, input, output, bidirectional, power_in, power_out, open_collector, no_connect, unspecified
    px: float
    py: float
    angle: int  # 0=right, 90=up, 180=left, 270=down (pointing into body)
    length: float = 2.54


@dataclass
class SymbolDef:
    name: str
    ref_prefix: str
    default_value: str
    footprint: str = ""
    datasheet: str = "~"
    manufacturer: str = ""
    mpn: str = ""
    description: str = ""
    is_power: bool = False
    hide_pin_numbers: bool = False
    hide_pin_names: bool = False
    pin_name_offset: float = 1.016
    units: int = 1
    body_rects: Dict[int, List[Tuple[float, float, float, float, str]]] = field(default_factory=dict)
    body_polys: Dict[int, List[Tuple[List[Tuple[float, float]], str]]] = field(default_factory=dict)
    body_texts: Dict[int, List[Tuple[float, float, str, float]]] = field(default_factory=dict)
    pins: Dict[int, List[PinDef]] = field(default_factory=dict)
    raw_sexpr: Optional[str] = None
    raw_unit_pins: Dict[int, List[PinDef]] = field(default_factory=dict)

    def get_unit_pins(self, unit: int) -> List[PinDef]:
        if self.raw_unit_pins:
            return self.raw_unit_pins.get(unit, [])
        return self.pins.get(unit, [])

    def to_sexpr(self, prefix_lib: bool = False) -> str:
        if self.raw_sexpr is not None:
            if not prefix_lib:
                return self.raw_sexpr
            return self.raw_sexpr.replace(
                f'(symbol "{self.name}"', f'(symbol "{LIB_NAME}:{self.name}"', 1
            )

        sym_id = f"{LIB_NAME}:{self.name}" if prefix_lib else self.name
        flags = []
        if self.is_power:
            flags.append("(power)")
        if self.hide_pin_numbers:
            flags.append("(pin_numbers hide)")
        pn_hide = " hide" if self.hide_pin_names else ""
        flags.append(f"(pin_names (offset {fmt(self.pin_name_offset)}){pn_hide})")
        in_bom = "no" if self.is_power else "yes"
        lines = [
            f'  (symbol "{sym_id}" {" ".join(flags)} (in_bom {in_bom}) (on_board yes)'
        ]
        # Base properties
        if self.is_power:
            ref_y = -2.54
            val_y = 3.81
        else:
            ref_y = 2.54
            val_y = -2.54
            if self.pins.get(1):
                ys = [p.py for p in self.pins[1]]
                ref_y = max(ys) + 3.81
                val_y = min(ys) - 3.81
        lines.append(
            f'    (property "Reference" "{esc(self.ref_prefix)}" (at 0 {fmt(ref_y)} 0) (effects (font (size 1.27 1.27)){" hide" if self.is_power else ""}))'
        )
        lines.append(
            f'    (property "Value" "{esc(self.default_value)}" (at 0 {fmt(val_y)} 0) (effects (font (size 1.27 1.27))))'
        )
        lines.append(
            f'    (property "Footprint" "{esc(self.footprint)}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))'
        )
        lines.append(
            f'    (property "Datasheet" "{esc(self.datasheet)}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))'
        )
        if not self.is_power:
            lines.append(
                f'    (property "Manufacturer" "{esc(self.manufacturer)}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))'
            )
            lines.append(
                f'    (property "MPN" "{esc(self.mpn)}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))'
            )
            lines.append(
                f'    (property "Description" "{esc(self.description)}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))'
            )
            lines.append(
                f'    (property "DNP" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))'
            )

        for u in range(1, self.units + 1):
            lines.append(f'    (symbol "{self.name}_{u}_0"')
            for x1, y1, x2, y2, fill in self.body_rects.get(u, []):
                lines.append(
                    f'      (rectangle (start {fmt(x1)} {fmt(y1)}) (end {fmt(x2)} {fmt(y2)}) '
                    f'(stroke (width 0.254) (type default)) (fill (type {fill})))'
                )
            for pts, fill in self.body_polys.get(u, []):
                pt_str = " ".join(f"(xy {fmt(px)} {fmt(py)})" for px, py in pts)
                lines.append(
                    f'      (polyline (pts {pt_str}) (stroke (width 0.254) (type default)) (fill (type {fill})))'
                )
            for tx, ty, txt, sz in self.body_texts.get(u, []):
                lines.append(
                    f'      (text "{esc(txt)}" (at {fmt(tx)} {fmt(ty)} 0) (effects (font (size {fmt(sz)} {fmt(sz)}))))'
                )
            lines.append("    )")
            lines.append(f'    (symbol "{self.name}_{u}_1"')
            for p in self.pins.get(u, []):
                lines.append(
                    f'      (pin {p.ptype} line (at {fmt(p.px)} {fmt(p.py)} {p.angle}) (length {fmt(p.length)}) '
                    f'(name "{esc(p.name)}" (effects (font (size 1.016 1.016)))) '
                    f'(number "{esc(p.number)}" (effects (font (size 1.016 1.016)))))'
                )
            lines.append("    )")
        lines.append("  )")
        return "\n".join(lines)


def make_ic_symbol(
    name: str,
    ref_prefix: str,
    value: str,
    footprint: str,
    manufacturer: str,
    mpn: str,
    description: str,
    left_pins: List[Tuple[str, str, str]],
    right_pins: List[Tuple[str, str, str]],
    top_pins: Optional[List[Tuple[str, str, str]]] = None,
    bottom_pins: Optional[List[Tuple[str, str, str]]] = None,
    half_w: Optional[float] = None,
    pitch: float = 2.54,
    datasheet: str = "~",
) -> SymbolDef:
    top_pins = top_pins or []
    bottom_pins = bottom_pins or []
    max_lr = max(len(left_pins), len(right_pins), 1)
    max_tb = max(len(top_pins), len(bottom_pins), 0)
    max_name = max(
        [len(p[1]) for p in left_pins + right_pins + top_pins + bottom_pins] + [4]
    )
    if half_w is None:
        raw_hw = max(10.16, math.ceil((max_name * 1.15 + 7.62) / 2.54) * 2.54)
        min_tb_hw = math.ceil(((max_tb + 2) * 2.54 / 2.0) / 2.54) * 2.54
        half_w = max(raw_hw, min_tb_hw)
    half_h = max(5.08, math.ceil(((max_lr + 1) * pitch / 2.0) / 2.54) * 2.54)
    pin_len = 2.54

    pins: List[PinDef] = []
    # Left pins top-to-bottom
    start_y_l = ((len(left_pins) - 1) / 2.0) * pitch
    start_y_l = round(start_y_l / 2.54) * 2.54 if pitch == 2.54 else start_y_l
    y_top_l = ((len(left_pins) - 1) * pitch) / 2.0
    # Snap centers nicely to 2.54mm grid
    top_y_l = math.floor(len(left_pins) / 2) * 2.54
    for idx, (num, pname, ptype) in enumerate(left_pins):
        py = round((top_y_l - idx * pitch) / 1.27) * 1.27
        if abs(py) > half_h - 2.54:
            half_h = math.ceil((abs(py) + 2.54) / 2.54) * 2.54
        pins.append(PinDef(str(num), pname, ptype, -half_w - pin_len, py, 0, pin_len))

    top_y_r = math.floor(len(right_pins) / 2) * 2.54
    for idx, (num, pname, ptype) in enumerate(right_pins):
        py = round((top_y_r - idx * pitch) / 1.27) * 1.27
        if abs(py) > half_h - 2.54:
            half_h = math.ceil((abs(py) + 2.54) / 2.54) * 2.54
        pins.append(PinDef(str(num), pname, ptype, half_w + pin_len, py, 180, pin_len))

    left_x_t = -math.floor(len(top_pins) / 2) * 2.54
    for idx, (num, pname, ptype) in enumerate(top_pins):
        px = left_x_t + idx * 2.54
        pins.append(PinDef(str(num), pname, ptype, px, half_h + pin_len, 270, pin_len))

    left_x_b = -math.floor(len(bottom_pins) / 2) * 2.54
    for idx, (num, pname, ptype) in enumerate(bottom_pins):
        px = left_x_b + idx * 2.54
        pins.append(PinDef(str(num), pname, ptype, px, -half_h - pin_len, 90, pin_len))

    return SymbolDef(
        name=name,
        ref_prefix=ref_prefix,
        default_value=value,
        footprint=footprint,
        datasheet=datasheet,
        manufacturer=manufacturer,
        mpn=mpn,
        description=description,
        pin_name_offset=1.016,
        units=1,
        body_rects={1: [(-half_w, half_h, half_w, -half_h, "background")]},
        pins={1: pins},
    )


def convert_rt1176_symbol(path: str) -> SymbolDef:
    """Convert MIMXRT1176.kicad_sym (KiCad 9/10) into clean KiCad 7 12-unit symbol."""
    raw = open(path, encoding="utf-8").read()
    # Extract outer (symbol "MIMXRT1176DVMAA_Split" ... ) excluding outer wrapper
    idx = raw.find('(symbol "MIMXRT1176DVMAA_Split"')
    assert idx >= 0, "Could not find MIMXRT1176DVMAA_Split"
    inner = raw[idx:].rsplit(")", 1)[0].strip()

    inner = inner.replace('"MIMXRT1176DVMAA_Split', '"MIMXRT1176CVM8A')
    inner = re.sub(r'\(exclude_from_sim\s+\S+\)\s*', '', inner)
    inner = re.sub(r'\(unit_name\s+"[^"]*"\)\s*', '', inner)
    inner = inner.replace('(hide yes)', 'hide')
    inner = inner.replace('(hide no)', '')
    inner = inner.replace(
        '(property "Value" "MIMXRT1176DVMAA"',
        '(property "Value" "MIMXRT1176CVM8A"',
    )
    inner = re.sub(
        r'\(property "Footprint" "[^"]*"',
        '(property "Footprint" "Package_BGA:NXP_MAPBGA-289_14x14mm_Layout17x17_P0.8mm"',
        inner,
    )
    inner = re.sub(
        r'\(property "LCSC" "[^"]*"[^\n]*\n',
        '',
        inner,
    )
    # Append MPN and DNP properties cleanly right after Manufacturer property
    inner = re.sub(
        r'(\(property "Manufacturer" "NXP"[^\n]+\))',
        r'\1\n\t\t(property "MPN" "MIMXRT1176CVM8A" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n\t\t(property "DNP" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
        inner,
    )
    # Indent to 2 spaces cleanly
    sexpr = "\n".join("  " + line.lstrip("\t") for line in inner.splitlines())

    # Parse all 12 unit pins
    unit_pins: Dict[int, List[PinDef]] = {}
    blocks = re.split(r'\(symbol "MIMXRT1176CVM8A_(\d+)_1"', sexpr)
    for i in range(1, len(blocks), 2):
        u = int(blocks[i])
        body = blocks[i + 1]
        plist: List[PinDef] = []
        for m in re.finditer(
            r'\(pin\s+(\S+)\s+\S+\s+\(at\s+([-\d.]+)\s+([-\d.]+)\s+(\d+)\)\s+\(length\s+([-\d.]+)\).*?\(name\s+"([^"]+)".*?\(number\s+"([^"]+)"',
            body,
            re.S,
        ):
            ptype, px, py, ang, plen, pname, pnum = m.groups()
            plist.append(PinDef(pnum, pname, ptype, float(px), float(py), int(ang), float(plen)))
        unit_pins[u] = plist

    return SymbolDef(
        name="MIMXRT1176CVM8A",
        ref_prefix="U",
        default_value="MIMXRT1176CVM8A",
        footprint="Package_BGA:NXP_MAPBGA-289_14x14mm_Layout17x17_P0.8mm",
        manufacturer="NXP Semiconductors",
        mpn="MIMXRT1176CVM8A",
        description="i.MX RT1176 Crossover MCU (1 GHz CM7 + 400 MHz CM4, MAPBGA-289)",
        units=12,
        raw_sexpr=sexpr,
        raw_unit_pins=unit_pins,
    )


def make_power_symbol(name: str, is_gnd: bool = False) -> SymbolDef:
    if is_gnd:
        polys = {1: [([(0, 0), (0, -1.27), (1.27, -1.27), (0, -2.54), (-1.27, -1.27), (0, -1.27)], "outline")]}
        pins = {1: [PinDef("1", name, "power_in", 0, 0, 270, 0)]}
    else:
        polys = {1: [([(-0.762, 1.27), (0, 2.54), (0.762, 1.27), (0, 1.27)], "outline"), ([(0, 0), (0, 2.54)], "none")]}
        pins = {1: [PinDef("1", name, "power_in", 0, 0, 90, 0)]}
    return SymbolDef(
        name=f"PWR_{name}",
        ref_prefix="#PWR",
        default_value=name,
        is_power=True,
        hide_pin_numbers=True,
        hide_pin_names=True,
        pin_name_offset=0.0,
        body_polys=polys,
        pins=pins,
    )


class PlacedSymbol:
    def __init__(self, ref: str, sym: SymbolDef, x: float, y: float, rot: int, unit: int):
        self.ref = ref
        self.sym = sym
        self.x = x
        self.y = y
        self.rot = rot
        self.unit = unit

    def pin_pos(self, pin_num: str) -> Tuple[float, float, int]:
        for p in self.sym.get_unit_pins(self.unit):
            if p.number == str(pin_num):
                cos_t, sin_t = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[self.rot]
                rx = p.px * cos_t - p.py * sin_t
                ry = p.px * sin_t + p.py * cos_t
                wx = round(self.x + rx, 3)
                wy = round(self.y - ry, 3)
                out_ang = (p.angle + 180 + self.rot) % 360
                return wx, wy, out_ang
        raise KeyError(f"Pin {pin_num} not found on {self.ref} unit {self.unit} ({self.sym.name})")


class SchCanvas:
    def __init__(
        self,
        filename: str,
        title: str,
        sheet_uuid: str,
        parent_path: str,
        page_num: int,
        paper: str = "A3",
        lib: Optional[Dict[str, SymbolDef]] = None,
    ):
        self.filename = filename
        self.title = title
        self.sheet_uuid = sheet_uuid
        self.hier_path = f"{parent_path}/{sheet_uuid}" if parent_path != "/" else f"/{sheet_uuid}"
        self.page_num = page_num
        self.paper = paper
        self.lib = lib or {}
        self.used_syms: Dict[str, SymbolDef] = {}
        self.items: List[str] = []
        self._seq = 0
        self._pwr_seq = 100 * page_num

    def _u(self, tag: str) -> str:
        self._seq += 1
        return det_uuid(f"{self.filename}:{self._seq}:{tag}")

    def add_text(self, text: str, x: float, y: float, size: float = 2.0, bold: bool = True) -> None:
        b = " bold" if bold else ""
        self.items.append(
            f'  (text "{esc(text)}" (at {fmt(x)} {fmt(y)} 0) (effects (font (size {fmt(size)} {fmt(size)}){b}) (justify left)) (uuid "{self._u("txt")}"))'
        )

    def add_box(self, x1: float, y1: float, x2: float, y2: float, width: float = 0.254, stroke_type: str = "dash") -> None:
        self.items.append(
            f'  (polyline (pts (xy {fmt(x1)} {fmt(y1)}) (xy {fmt(x2)} {fmt(y1)}) (xy {fmt(x2)} {fmt(y2)}) (xy {fmt(x1)} {fmt(y2)}) (xy {fmt(x1)} {fmt(y1)})) '
            f'(stroke (width {fmt(width)}) (type {stroke_type})) (fill (type none)) (uuid "{self._u("box")}"))'
        )

    def add_line(self, x1: float, y1: float, x2: float, y2: float, width: float = 0.381, stroke_type: str = "dash_dot") -> None:
        self.items.append(
            f'  (polyline (pts (xy {fmt(x1)} {fmt(y1)}) (xy {fmt(x2)} {fmt(y2)})) '
            f'(stroke (width {fmt(width)}) (type {stroke_type})) (uuid "{self._u("line")}"))'
        )

    def add_wire(self, x1: float, y1: float, x2: float, y2: float) -> None:
        if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
            return
        self.items.append(
            f'  (wire (pts (xy {fmt(x1)} {fmt(y1)}) (xy {fmt(x2)} {fmt(y2)})) (stroke (width 0) (type default)) (uuid "{self._u("w")}"))'
        )

    def add_no_connect(self, x: float, y: float) -> None:
        self.items.append(f'  (no_connect (at {fmt(x)} {fmt(y)}) (uuid "{self._u("nc")}"))')

    def add_global_label(self, name: str, x: float, y: float, angle: int = 0, shape: str = "bidirectional") -> None:
        self.items.append(
            f'  (global_label "{esc(name)}" (shape {shape}) (at {fmt(x)} {fmt(y)} {angle}) (fields_autoplaced) '
            f'(effects (font (size 1.016 1.016))) (uuid "{self._u("gl")}"))'
        )

    def add_power(self, rail: str, x: float, y: float, rot: int = 0) -> None:
        sym_key = f"PWR_{rail}"
        sym = self.lib[sym_key]
        self.used_syms[sym.name] = sym
        self._pwr_seq += 1
        ref = f"#PWR{self._pwr_seq:04d}"
        u = self._u(ref)
        pin_u = self._u(f"{ref}.1")
        self.items.append(
            f'  (symbol (lib_id "{LIB_NAME}:{sym.name}") (at {fmt(x)} {fmt(y)} {rot}) (unit 1) '
            f'(in_bom no) (on_board yes) (dnp no)\n'
            f'    (uuid "{u}")\n'
            f'    (property "Reference" "{ref}" (at {fmt(x)} {fmt(y - 2.54)} 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'    (property "Value" "{esc(rail)}" (at {fmt(x)} {fmt(y + (4.5 if "GND" in rail else -4.0))} 0) (effects (font (size 1.016 1.016))))\n'
            f'    (property "Footprint" "" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'    (property "Datasheet" "" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'    (pin "1" (uuid "{pin_u}"))\n'
            f'    (instances (project "{PROJECT_NAME}" (path "{self.hier_path}" (reference "{ref}") (unit 1))))\n'
            f'  )'
        )

    def place_sym(
        self,
        sym_name: str,
        ref: str,
        value: str,
        x: float,
        y: float,
        rot: int = 0,
        unit: int = 1,
        footprint: Optional[str] = None,
        manufacturer: Optional[str] = None,
        mpn: Optional[str] = None,
        description: Optional[str] = None,
        dnp: bool = False,
        ref_dx: float = 0.0,
        ref_dy: float = -3.81,
        val_dx: float = 0.0,
        val_dy: float = 3.81,
    ) -> PlacedSymbol:
        sym = self.lib[sym_name]
        self.used_syms[sym.name] = sym
        fp = footprint if footprint is not None else sym.footprint
        mfg = manufacturer if manufacturer is not None else sym.manufacturer
        mpn_s = mpn if mpn is not None else sym.mpn
        desc = description if description is not None else sym.description
        dnp_str = "yes" if dnp else "no"
        dnp_prop = "DNP" if dnp else ""
        u = self._u(f"{ref}_u{unit}")
        pin_lines = "\n".join(
            f'    (pin "{esc(p.number)}" (uuid "{self._u(f"{ref}.u{unit}.{p.number}")}"))'
            for p in sym.get_unit_pins(unit)
        )
        # Compact label offsets for 2-pin passives when rot=0
        if sym.name in ("R", "C", "C_POL", "L", "FB", "D", "D_ZENER", "D_SCHOTTKY", "F_PTC"):
            if rot in (0, 180):
                ref_dx, ref_dy = (3.81 if ref_dx == 0 else ref_dx), -1.0
                val_dx, val_dy = (3.81 if val_dx == 0 else val_dx), 1.0
            else:
                ref_dx, ref_dy = 0.0, -3.2
                val_dx, val_dy = 0.0, 3.2
        elif ref_dy == -3.81 and sym.get_unit_pins(unit):
            ys = [p.py for p in sym.get_unit_pins(unit)]
            ref_dy = -(max(ys) + 3.81) if not sym.raw_sexpr else -44.0
            val_dy = -(min(ys) - 3.81) if not sym.raw_sexpr else 44.0

        self.items.append(
            f'  (symbol (lib_id "{LIB_NAME}:{sym.name}") (at {fmt(x)} {fmt(y)} {rot}) (unit {unit}) '
            f'(in_bom yes) (on_board yes) (dnp {dnp_str})\n'
            f'    (uuid "{u}")\n'
            f'    (property "Reference" "{esc(ref)}" (at {fmt(x + ref_dx)} {fmt(y + ref_dy)} 0) (effects (font (size 1.143 1.143))))\n'
            f'    (property "Value" "{esc(value)}" (at {fmt(x + val_dx)} {fmt(y + val_dy)} 0) (effects (font (size 1.143 1.143))))\n'
            f'    (property "Footprint" "{esc(fp)}" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.016 1.016)) hide))\n'
            f'    (property "Datasheet" "{esc(sym.datasheet)}" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.016 1.016)) hide))\n'
            f'    (property "Manufacturer" "{esc(mfg)}" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.016 1.016)) hide))\n'
            f'    (property "MPN" "{esc(mpn_s)}" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.016 1.016)) hide))\n'
            f'    (property "Description" "{esc(desc)}" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.016 1.016)) hide))\n'
            f'    (property "DNP" "{esc(dnp_prop)}" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.016 1.016)) hide))\n'
            f'{pin_lines}\n'
            f'    (instances (project "{PROJECT_NAME}" (path "{self.hier_path}" (reference "{esc(ref)}") (unit {unit}))))\n'
            f'  )'
        )
        return PlacedSymbol(ref, sym, x, y, rot, unit)

    def connect(
        self,
        ps: PlacedSymbol,
        pin_num: str,
        target: str,
        stub: float = 5.08,
        bend_dx: float = 0.0,
        bend_dy: float = 0.0,
    ) -> None:
        wx, wy, out_ang = ps.pin_pos(pin_num)
        if target == "NC":
            self.add_no_connect(wx, wy)
            return
        vx = {0: 1, 90: 0, 180: -1, 270: 0}[out_ang]
        vy = {0: 0, 90: -1, 180: 0, 270: 1}[out_ang]
        ex = round(wx + vx * stub + bend_dx, 3)
        ey = round(wy + vy * stub + bend_dy, 3)
        if bend_dx == 0 and bend_dy == 0:
            self.add_wire(wx, wy, ex, ey)
            lbl_ang = out_ang
        else:
            mx = round(wx + vx * stub, 3)
            my = round(wy + vy * stub, 3)
            self.add_wire(wx, wy, mx, my)
            self.add_wire(mx, my, ex, ey)
            lbl_ang = 0 if bend_dx >= 0 else 180

        if f"PWR_{target}" in self.lib:
            # Pin of power symbol is at (0,0), so placing at (ex, ey) with
            # matching rotation keeps every 2.54 mm IC pin row 100% isolated.
            if "GND" in target:
                pwr_rot = {270: 0, 90: 180, 0: 90, 180: 270}[out_ang]
            else:
                pwr_rot = {90: 0, 270: 180, 0: 270, 180: 90}[out_ang]
            self.add_power(target, ex, ey, pwr_rot)
        else:
            if out_ang == 90 and bend_dx == 0 and bend_dy == 0:
                lbl_ang = 90
            elif out_ang == 270 and bend_dx == 0 and bend_dy == 0:
                lbl_ang = 270
            self.add_global_label(target, ex, ey, lbl_ang)

    def place_shunt(
        self,
        sym_name: str,
        ref: str,
        value: str,
        x: float,
        y: float,
        net_top: str,
        net_bot: str,
        footprint: str,
        mpn: str,
        mfg: str,
        desc: str,
        dnp: bool = False,
        rot: int = 0,
    ) -> PlacedSymbol:
        ps = self.place_sym(
            sym_name, ref, value, x, y, rot=rot, footprint=footprint,
            manufacturer=mfg, mpn=mpn, description=desc, dnp=dnp
        )
        self.connect(ps, "1", net_top, stub=2.54)
        self.connect(ps, "2", net_bot, stub=2.54)
        return ps

    def add_sheet_box(
        self,
        name: str,
        sheetfile: str,
        inst_uuid: str,
        page_num: int,
        x: float,
        y: float,
        w: float,
        h: float,
    ) -> None:
        self.items.append(
            f'  (sheet (at {fmt(x)} {fmt(y)}) (size {fmt(w)} {fmt(h)}) (fields_autoplaced)\n'
            f'    (stroke (width 0.254) (type solid)) (fill (color 245 248 252 0.8))\n'
            f'    (uuid "{inst_uuid}")\n'
            f'    (property "Sheet name" "{esc(name)}" (at {fmt(x)} {fmt(y - 1.5)} 0) (effects (font (size 1.524 1.524) bold) (justify left bottom)))\n'
            f'    (property "Sheet file" "{esc(sheetfile)}" (at {fmt(x)} {fmt(y + h + 1.8)} 0) (effects (font (size 1.27 1.27)) (justify left top)))\n'
            f'    (instances (project "{PROJECT_NAME}" (path "/{self.sheet_uuid}" (page "{page_num}"))))\n'
            f'  )'
        )

    def render(self, is_root: bool = False) -> str:
        libs = "\n".join(self.used_syms[k].to_sexpr(prefix_lib=True) for k in sorted(self.used_syms))
        body = "\n".join(self.items)
        tail = ""
        if is_root:
            tail = f'\n  (sheet_instances\n    (path "/" (page "1"))\n  )'
        return (
            f'(kicad_sch (version 20230121) (generator eeschema)\n'
            f'  (uuid "{self.sheet_uuid}")\n'
            f'  (paper "{self.paper}")\n'
            f'  (title_block\n'
            f'    (title "{esc(self.title)}")\n'
            f'    (date "2026-12-18")\n'
            f'    (rev "V1 Rev A")\n'
            f'    (company "Open Marine Stereo Project (Apache-2.0)")\n'
            f'    (comment 1 "MIMXRT1176CVM8A | TAS6584-Q1 4x50W | NMEA 2000 ISO1042 | Zephyr RTOS")\n'
            f'  )\n'
            f'  (lib_symbols\n{libs}\n  )\n'
            f'{body}{tail}\n'
            f')\n'
        )
