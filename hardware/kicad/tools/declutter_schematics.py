"""Netlist-safe declutter for the procedurally generated marine-stereo sheets.

Every pin on these sheets is wired as: pin end -> straight stub wire -> global
label or power symbol. This moves only:

* stub length along the pin's outward direction (the stub stays straight),
* label orientation (outward, or perpendicular to the stub),
* power-symbol rotation (outward or conventional GND-down / rail-up) + value text,
* Reference/Value field placement of ordinary symbols (horizontal, centred),
* small parts whose every pin ends in such a stub (or a no-connect / nothing):
  the part shifts on the 2.54 mm grid together with its stubs, labels and fields.

Candidates that would put a connection point on anything else are rejected, so
connectivity cannot change (the caller re-verifies with a netlist diff anyway).

Geometry comes from kicad-mcp-server's schematic_legibility check, with label
outlines and clearances inflated so the result also reads well on a render.
"""

import math
import random
import sys
import uuid
from collections import defaultdict
from pathlib import Path

import os  # noqa: E402

# Geometry helpers come from kicad-mcp-server (https://github.com/mixelpixx/kicad-mcp-server).
# Run with its venv python: $KICAD_MCP_SERVER/venv/bin/python3 declutter_schematics.py <sheets>
sys.path.insert(0, os.path.join(os.path.expanduser(os.environ.get(
    "KICAD_MCP_SERVER", "~/Documents/GitHub/kicad-mcp-server")), "python"))
import sexpdata  # noqa: E402
from commands import schematic_legibility as L  # noqa: E402
from commands.schematic_paper import PAPER_DIMENSIONS_MM  # noqa: E402

S = sexpdata.Symbol
CELL = 8.0
DIRS = {0: (1.0, 0.0), 90: (0.0, -1.0), 180: (-1.0, 0.0), 270: (0.0, 1.0)}
LABEL_THICK = 1.8  # global label outline thickness, x text size
STUBS = (1.27, 2.54, 3.81, 5.08, 7.62, 10.16)
FIXED = -1


def key(x, y):
    return (round(x, 2), round(y, 2))


def vdir(dx, dy):
    for a, (ux, uy) in DIRS.items():
        if abs(ux - dx) < 1e-6 and abs(uy - dy) < 1e-6:
            return a
    return None


def set_at(node, x, y, a=None):
    at = L.first(node, "at")
    at[1] = round(x, 4)
    at[2] = round(y, 4)
    if a is not None:
        if len(at) > 3:
            at[3] = int(a)
        else:
            at.append(int(a))


def set_justify(node, words):
    eff = L.first(node, "effects")
    if eff is None:
        return
    for j in L.find(eff, "justify"):
        eff.remove(j)
    if words:
        eff.append([S("justify")] + [S(w) for w in words])


def prop(sym, name):
    for p in L.find(sym, "property"):
        if str(p[1]) == name:
            return p
    return None


def shrink(b, d=0.3):
    return (b[0] + d, b[1] + d, b[2] - d, b[3] - d)


def grow(b, d):
    return (b[0] - d, b[1] - d, b[2] + d, b[3] + d)


def label_box(x, y, a, name, size, just):
    b = L.text_box(x, y, a, name, size, just, label=True, is_label=True)
    t = size[1] * LABEL_THICK / 2
    ext = size[0] * 1.2  # rendered outline runs ~1.2 x size past the model's text+flag
    if a == 0:
        b = (b[0], b[1], b[2] + ext, b[3])
    elif a == 180:
        b = (b[0] - ext, b[1], b[2], b[3])
    elif a == 90:
        b = (b[0], b[1] - ext, b[2], b[3])
    else:
        b = (b[0], b[1], b[2], b[3] + ext)
    if a in (0, 180):
        cy = (b[1] + b[3]) / 2
        return (b[0], cy - t, b[2], cy + t)
    cx = (b[0] + b[2]) / 2
    return (cx - t, b[1], cx + t, b[3])


def text_vs_body(tb, towner, body):
    ib = tb
    if ib[0] >= ib[2] or ib[1] >= ib[3]:
        return False
    if towner is not None and towner == body["ref"]:
        return any(L.segment_crosses_box(s, ib) for s in body["segs"])
    if any(L.segment_crosses_box(s, ib) for s in body["segs"]):
        return True
    core = body["core"]
    cx, cy = (tb[0] + tb[2]) / 2, (tb[1] + tb[3]) / 2
    return core is not None and core[0] < cx < core[2] and core[1] < cy < core[3]


def seg_vs_body(seg, body):
    if any(L.segments_cross(seg, s) for s in body["lines"]):
        return True
    core = body["core"]
    if core is None:
        return False
    return L.segment_crosses_box(seg, shrink(core, 0.05))


def point_on_seg(p, seg, eps=0.01):
    (ax, ay), (bx, by) = seg
    px, py = p
    if abs(ax - bx) < eps:
        return abs(px - ax) < eps and min(ay, by) - eps <= py <= max(ay, by) + eps
    if abs(ay - by) < eps:
        return abs(py - ay) < eps and min(ax, bx) - eps <= px <= max(ax, bx) + eps
    cross = (bx - ax) * (py - ay) - (by - ay) * (px - ax)
    if abs(cross) > eps * math.hypot(bx - ax, by - ay):
        return False
    return min(ax, bx) - eps <= px <= max(ax, bx) + eps and min(ay, by) - eps <= py <= max(ay, by) + eps


def seg_box(seg, pad=0.0):
    (ax, ay), (bx, by) = seg
    return (min(ax, bx) - pad, min(ay, by) - pad, max(ax, bx) + pad, max(ay, by) + pad)


def pair_cost(it, o):
    """Clash cost between two items (texts, bodies, wires) of different groups."""
    k1, k2 = it["kind"], o["kind"]
    if k1 == "wire" and k2 == "wire":
        return 10 if L.segments_cross(it["seg"], o["seg"]) else 0
    if k1 == "wire" and k2 != "wire":
        return pair_cost(o, it)
    if k1 == "body" and k2 == "text":
        return pair_cost(o, it)
    if k1 == "text":
        if k2 == "text":
            return 10 if L.overlap(it["box"], o["box"], pad=-0.3) else 0
        if k2 == "body":
            return 10 if text_vs_body(grow(it["box"], 0.25), it["owner"], o) else 0
        if k2 == "wire":
            return 4 if L.segment_crosses_box(o["seg"], grow(it["box"], 0.25)) else 0
    if k1 == "body":
        if k2 == "body":
            return 10 if L.bodies_overlap(it["lines"], o["lines"]) else 0
        if k2 == "wire":
            if o.get("pin_ref") == it["ref"]:
                return 0
            if seg_vs_body(o["seg"], it):
                return 15
            if it["ref"].startswith("#") and L.segment_crosses_box(o["seg"], grow(it["core"] or it["bbox"], 0.35)):
                return 8
            return 0
    return 0


# ---------------------------------------------------------------- index


class Index:
    def __init__(self):
        self.cells = defaultdict(set)
        self.items = {}
        self.next = 0

    @staticmethod
    def _cells(box):
        x0, y0, x1, y1 = (int(math.floor(v / CELL)) for v in box)
        for i in range(x0, x1 + 1):
            for j in range(y0, y1 + 1):
                yield (i, j)

    def add(self, item):
        iid = self.next
        self.next += 1
        item["id"] = iid
        self.items[iid] = item
        for c in self._cells(item["bbox"]):
            self.cells[c].add(iid)
        return iid

    def remove(self, iid):
        item = self.items.pop(iid)
        for c in self._cells(item["bbox"]):
            self.cells[c].discard(iid)

    def near(self, box):
        seen = set()
        for c in self._cells(box):
            for iid in self.cells.get(c, ()):
                if iid not in seen:
                    seen.add(iid)
                    yield self.items[iid]


def mk_text(box, owner, group, name):
    return {"kind": "text", "box": box, "bbox": box, "owner": owner, "group": group, "name": name}


def mk_body(ref, bb, segs, core, drawn, group):
    lines = segs if ref.startswith("#") else drawn
    return {"kind": "body", "ref": ref, "bbox": bb, "segs": segs, "core": core, "drawn": drawn,
            "lines": lines, "group": group}


def mk_wire(seg, group, pin_ref=None):
    return {"kind": "wire", "seg": seg, "bbox": seg_box(seg, 0.01), "group": group, "pin_ref": pin_ref}


# ---------------------------------------------------------------- sheet model


class Sheet:
    def __init__(self, path, moves=True):
        self.path = Path(path)
        self.moves = moves
        self.data = sexpdata.loads(self.path.read_text(encoding="utf-8"))
        paper = L.first(self.data, "paper")
        name = str(paper[1]) if paper else "A4"
        pw, ph = PAPER_DIMENSIONS_MM.get(name, PAPER_DIMENSIONS_MM["A4"])
        if paper and S("portrait") in paper:
            pw, ph = ph, pw
        self.frame = (12.0, 12.0, pw - 12.0, ph - 12.0)
        self.title = (pw - 120.0, ph - 44.0, pw - 10.0, ph - 10.0)
        self.libs = {str(sd[1]): sd for sd in L.find(L.first(self.data, "lib_symbols"), "symbol")}
        self.lib_cache = {}
        self.idx = Index()
        self.group_items = defaultdict(list)
        self.points = defaultdict(int)
        self.point_cells = defaultdict(set)
        self._build()

    # -- lib helpers
    def lib_info(self, name, unit):
        k = (name, unit)
        if k not in self.lib_cache:
            sd = self.libs.get(name)
            if sd is None:
                self.lib_cache[k] = None
            else:
                pins = []
                for g in L.lib_graphics(sd, unit):
                    if str(g[0]) == "pin":
                        px, py, pa = L.at_of(g)
                        num = L.first(g, "number")
                        pins.append((str(num[1]) if num else "", px, py, pa))
                self.lib_cache[k] = {
                    "bbox": L.lib_bbox(sd, unit),
                    "segs": L.lib_segments(sd, unit),
                    "core": L.lib_bbox(sd, unit, pins=False),
                    "drawn": L.lib_segments(sd, unit, pins=False),
                    "pins": pins,
                }
        return self.lib_cache[k]

    def body_item(self, s, x, y, rot, group):
        li = self.lib_info(s["name"], s["unit"])
        if li is None or li["bbox"] is None:
            return None
        m = s["mirror"]
        bb = L.place_box(li["bbox"], x, y, rot, m)
        segs = L.place_segments(li["segs"], x, y, rot, m)
        core = L.place_box(li["core"], x, y, rot, m) if li["core"] else None
        drawn = L.place_segments(li["drawn"], x, y, rot, m)
        return mk_body(s["ref"], bb, segs, core, drawn, group)

    # -- dynamic connection points
    def add_point(self, k):
        self.points[k] += 1
        self.point_cells[(int(k[0] // CELL), int(k[1] // CELL))].add(k)

    def del_point(self, k):
        self.points[k] -= 1
        if self.points[k] <= 0:
            del self.points[k]
            self.point_cells[(int(k[0] // CELL), int(k[1] // CELL))].discard(k)

    def points_near(self, box):
        x0, y0, x1, y1 = (int(math.floor(v / CELL)) for v in box)
        for i in range(x0, x1 + 1):
            for j in range(y0, y1 + 1):
                yield from list(self.point_cells.get((i, j), ()))

    # -- build
    def _build(self):
        d = self.data
        self.symbols = []
        pin_at = defaultdict(list)
        for sym in L.find(d, "symbol"):
            lid = L.first(sym, "lib_name") or L.first(sym, "lib_id")
            x, y, rot = L.at_of(sym)
            refp = prop(sym, "Reference")
            mir = L.first(sym, "mirror")
            rec = {"node": sym, "name": str(lid[1]), "x": x, "y": y, "rot": int(round(rot)) % 360,
                   "unit": int(L.first(sym, "unit")[1]) if L.first(sym, "unit") else 1,
                   "mirror": str(mir[1]) if mir else None, "ref": str(refp[2]) if refp else "",
                   "pins": []}
            rec["power"] = rec["ref"].startswith("#")
            li = self.lib_info(rec["name"], rec["unit"])
            if li:
                for num, px, py, pa in li["pins"]:
                    ex, ey = L.place_point(px, py, x, y, rec["rot"], rec["mirror"])
                    bx, by = L.place_point(px + math.cos(math.radians(pa)), py + math.sin(math.radians(pa)),
                                           x, y, rec["rot"], rec["mirror"])
                    rec["pins"].append((num, ex, ey, (ex - bx, ey - by)))
                    pin_at[key(ex, ey)].append((rec, num, (ex - bx, ey - by)))
            self.symbols.append(rec)
        self.wires = []
        wires_at = defaultdict(list)
        for w in L.find(d, "wire"):
            xy = [(float(q[1]), float(q[2])) for q in L.find(L.first(w, "pts"), "xy")]
            if len(xy) != 2:
                continue
            rec = {"node": w, "p": xy}
            self.wires.append(rec)
            wires_at[key(*xy[0])].append(rec)
            wires_at[key(*xy[1])].append(rec)
        self.labels = []
        label_at = defaultdict(list)
        for tag in ("label", "global_label", "hierarchical_label"):
            for lab in L.find(d, tag):
                x, y, a = L.at_of(lab)
                rec = {"node": lab, "tag": tag, "x": x, "y": y, "a": int(round(a)) % 360,
                       "name": str(lab[1]), "size": L.text_size(lab)}
                self.labels.append(rec)
                label_at[key(x, y)].append(rec)
        self.ncs = defaultdict(list)
        for n in L.find(d, "no_connect"):
            x, y, _ = L.at_of(n)
            self.ncs[key(x, y)].append(n)
        junction_keys = {key(*L.at_of(n)[:2]) for n in L.find(d, "junction")}
        power_at = defaultdict(list)
        for s in self.symbols:
            if s["power"]:
                power_at[key(s["x"], s["y"])].append(s)

        # ---- stub groups
        self.groups = {}
        gid = 0
        decos = [("label", lab, key(lab["x"], lab["y"])) for lab in self.labels if lab["tag"] == "global_label"]
        decos += [("power", s, key(s["x"], s["y"])) for s in self.symbols if s["power"]]
        pin_group = {}
        for kind, deco, ak in decos:
            ws = wires_at.get(ak, [])
            if len(ws) != 1 or ak in junction_keys or ak in self.ncs:
                continue
            if len(label_at.get(ak, [])) + len(power_at.get(ak, [])) != 1:
                continue
            if len(pin_at.get(ak, [])) != (1 if kind == "power" else 0):
                continue
            w = ws[0]
            p0, p1 = w["p"]
            P = p1 if key(*p0) == ak else p0
            pk = key(*P)
            if (len(wires_at.get(pk, [])) != 1 or pk in junction_keys or label_at.get(pk)
                    or power_at.get(pk) or pk in self.ncs):
                continue
            pins = pin_at.get(pk, [])
            if len(pins) != 1 or pins[0][0]["power"]:
                continue
            srec, num, (odx, ody) = pins[0]
            A = (deco["x"], deco["y"])
            sdx, sdy = A[0] - P[0], A[1] - P[1]
            ln = math.hypot(sdx, sdy)
            on = math.hypot(odx, ody)
            if ln < 1e-6 or on < 1e-9:
                continue
            ux, uy = sdx / ln, sdy / ln
            if abs(ux * odx / on + uy * ody / on - 1) > 1e-3:
                continue
            d_ang = vdir(round(ux), round(uy))
            if d_ang is None:
                continue
            g = {"id": gid, "type": kind, "deco": deco, "wire": w, "P": P, "P0": P, "dir": d_ang,
                 "sym": srec, "state": (round(ln, 4), deco["a"] if kind == "label" else deco["rot"])}
            self.groups[gid] = g
            pin_group[(id(srec), num)] = gid
            gid += 1
        # ---- tap groups: a global label sitting on the middle of a pin-to-pin wire
        grouped_ids = {id(g["deco"]) for g in self.groups.values()}
        for lab in self.labels:
            if lab["tag"] != "global_label" or id(lab) in grouped_ids:
                continue
            ak = key(lab["x"], lab["y"])
            if wires_at.get(ak) or pin_at.get(ak) or power_at.get(ak) or len(label_at[ak]) != 1:
                continue
            hosts = [w for w in self.wires if point_on_seg((lab["x"], lab["y"]), tuple(w["p"]))]
            if len(hosts) != 1:
                continue
            (ax, ay), (bx, by) = hosts[0]["p"]
            if not (abs(ax - bx) < 1e-6 or abs(ay - by) < 1e-6):
                continue
            self.groups[gid] = {"id": gid, "type": "tap", "deco": lab, "wire": hosts[0],
                                "state": (lab["x"], lab["y"], lab["a"])}
            gid += 1
        # ---- field groups
        field_group = {}
        for s in self.symbols:
            if s["power"]:
                continue
            fields = [p for p in (prop(s["node"], "Reference"), prop(s["node"], "Value"))
                      if p is not None and not L.hidden(p) and str(p[2])]
            if not fields:
                continue
            st = tuple((L.at_of(p)[0], L.at_of(p)[1], int(round(L.at_of(p)[2]))) for p in fields)
            self.groups[gid] = {"id": gid, "type": "fields", "sym": s, "fields": fields, "state": st,
                                "orig_state": st}
            field_group[id(s)] = gid
            gid += 1
        # ---- clusters: parts whose pins only carry stub groups / NC / nothing
        clustered = {}
        if self.moves:
            for s in self.symbols:
                if s["power"] or not s["pins"]:
                    continue
                li = self.lib_info(s["name"], s["unit"])
                core = li["core"] if li else None
                if core is None or (core[2] - core[0]) * (core[3] - core[1]) > 1500:
                    continue
                members, ncs, ok = [], [], True
                for num, ex, ey, _ in s["pins"]:
                    k = key(ex, ey)
                    if (id(s), num) in pin_group:
                        members.append(pin_group[(id(s), num)])
                    elif k in self.ncs and not wires_at.get(k) and len(pin_at.get(k, [])) == 1:
                        ncs.extend(self.ncs[k])
                    elif (not wires_at.get(k) and not label_at.get(k) and len(pin_at.get(k, [])) == 1
                          and k not in junction_keys and not power_at.get(k)):
                        pass
                    else:
                        ok = False
                        break
                if not ok:
                    continue
                self.groups[gid] = {"id": gid, "type": "cluster", "sym": s, "members": members,
                                    "field": field_group.get(id(s)), "ncs": ncs, "state": (0.0, 0.0)}
                clustered[id(s)] = gid
                gid += 1

        # ---- index fixed things
        grouped_labels = {id(g["deco"]) for g in self.groups.values() if g["type"] in ("label", "tap")}
        grouped_power = {id(g["deco"]) for g in self.groups.values() if g["type"] == "power"}
        grouped_wires = {id(g["wire"]) for g in self.groups.values() if g["type"] in ("label", "power")}
        for s in self.symbols:
            if id(s) in grouped_power or id(s) in clustered:
                continue
            b = self.body_item(s, s["x"], s["y"], s["rot"], FIXED)
            if b:
                self.idx.add(b)
            for num, ex, ey, _ in s["pins"]:
                self.add_point(key(ex, ey))
            if id(s) not in field_group and not s["power"]:
                pass  # no visible fields
        for w in self.wires:
            if id(w) in grouped_wires:
                continue
            self.idx.add(mk_wire(tuple(w["p"]), FIXED))
            self.add_point(key(*w["p"][0]))
            self.add_point(key(*w["p"][1]))
        for lab in self.labels:
            if id(lab) in grouped_labels:
                continue
            if lab["tag"] == "label":
                box = L.text_box(lab["x"], lab["y"], lab["a"], lab["name"], lab["size"], L.justify(lab["node"]),
                                 label=False, is_label=True)
            else:
                box = label_box(lab["x"], lab["y"], lab["a"], lab["name"], lab["size"], L.justify(lab["node"]))
            self.idx.add(mk_text(box, None, FIXED, lab["name"]))
            self.add_point(key(lab["x"], lab["y"]))
        for t in L.find(d, "text"):
            x, y, a = L.at_of(t)
            lines = L.display_text(str(t[1])).split("\n")
            size = L.text_size(t)
            w = L.text_width(max(lines, key=len), size[0])
            h = (len(lines) - 1) * size[1] * 1.35 + size[1]
            self.idx.add(mk_text(L.block_box(x, y, int(round(a)) % 180, w, h, L.justify(t)), None, FIXED, "text"))
        for k in junction_keys:
            self.add_point(k)
        nc_clustered = {id(n) for g in self.groups.values() if g["type"] == "cluster" for n in g["ncs"]}
        for k, nodes in self.ncs.items():
            for n in nodes:
                if id(n) not in nc_clustered:
                    self.add_point(k)
        for g in self.groups.values():
            if g["type"] != "cluster":
                self.place(g, g["state"])
        for g in self.groups.values():
            if g["type"] == "cluster":
                self.place(g, g["state"])

    # ------------------------------------------------------------ geometry per group

    def stub_end(self, g, ln, P=None):
        ux, uy = DIRS[g["dir"]]
        P = P or g["P"]
        return (round(P[0] + ux * ln, 4), round(P[1] + uy * ln, 4))

    def geom(self, g, state, P=None, off=None):
        gid = g["id"]
        items, pts = [], []
        if g["type"] in ("label", "power"):
            P = P or g["P"]
            ln, a = state
            E = self.stub_end(g, ln, P)
            items.append(mk_wire((P, E), gid, g["sym"]["ref"]))
            pts += [key(*P), key(*E)]
            if g["type"] == "label":
                lab = g["deco"]
                just = {"left"} if a in (0, 90) else {"right"}
                items.append(mk_text(label_box(E[0], E[1], a, lab["name"], lab["size"], just), None, gid, lab["name"]))
                pts.append(key(*E))
            else:
                s = g["deco"]
                b = self.body_item(s, E[0], E[1], a, gid)
                if b:
                    items.append(b)
                vbox, _ = self.power_value(s, E, a)
                if vbox:
                    items.append(mk_text(vbox, s["ref"], gid, s["ref"] + ".Value"))
                pts.append(key(*E))
            return items, pts, (P, E)
        if g["type"] == "tap":
            x, y, a = state
            lab = g["deco"]
            just = {"left"} if a in (0, 90) else {"right"}
            items.append(mk_text(label_box(x, y, a, lab["name"], lab["size"], just), None, gid, lab["name"]))
            return items, [key(x, y)], None
        if g["type"] == "fields":
            s = g["sym"]
            for p, st in zip(g["fields"], state):
                box = L.field_box(st[0], st[1], st[2], str(p[2]), L.text_size(p), set(), s["rot"], s["mirror"])
                items.append(mk_text(box, s["ref"], gid, f"{s['ref']}.{p[1]}"))
            return items, pts, None
        # cluster: the body (pins as points); members handled by caller
        s = g["sym"]
        dx, dy = state
        b = self.body_item(s, s["x"] + dx, s["y"] + dy, s["rot"], gid)
        if b:
            items.append(b)
        for num, ex, ey, _ in s["pins"]:
            pts.append(key(ex + dx, ey + dy))
        return items, pts, None

    def power_pointing(self, s, rot):
        li = self.lib_info(s["name"], s["unit"])
        core = li["core"] or li["bbox"]
        cx, cy = (core[0] + core[2]) / 2, (core[1] + core[3]) / 2
        px, py = L.place_point(cx, cy, 0, 0, rot, s["mirror"])
        if abs(px) > abs(py):
            return 0 if px > 0 else 180
        return 270 if py > 0 else 90

    def power_rot_for(self, s, direction):
        for r in (0, 90, 180, 270):
            if self.power_pointing(s, r) == direction:
                return r
        return None

    def power_value(self, s, E, rot):
        vp = prop(s["node"], "Value")
        if vp is None or L.hidden(vp):
            return None, None
        txt = str(vp[2])
        size = L.text_size(vp)
        w, h = L.text_width(L.display_text(txt), size[0]), L.text_height(size[1])
        li = self.lib_info(s["name"], s["unit"])
        bb = L.place_box(li["bbox"], E[0], E[1], rot, s["mirror"])
        pd = self.power_pointing(s, rot)
        gap = 0.5
        if pd == 0:
            c = (bb[2] + gap + w / 2, E[1])
        elif pd == 180:
            c = (bb[0] - gap - w / 2, E[1])
        elif pd == 90:
            c = (E[0], bb[1] - gap - h / 2)
        else:
            c = (E[0], bb[3] + gap + h / 2)
        fa = 90 if rot in (90, 270) else 0
        return L.field_box(c[0], c[1], fa, txt, size, set(), rot, s["mirror"]), (c[0], c[1], fa)

    # ------------------------------------------------------------ candidates

    def candidates(self, g):
        t = g["type"]
        if t == "label":
            d = g["dir"]
            return [((ln, a), pen + 0.12 * ln / 1.27) for ln in STUBS
                    for a, pen in ((d, 0.0), ((d + 90) % 360, 1.5), ((d + 270) % 360, 1.5))]
        if t == "power":
            s, d = g["deco"], g["dir"]
            conv = 270 if self.power_pointing(s, 0) == 270 else 90
            rots = []
            r_out = self.power_rot_for(s, d)
            if r_out is not None:
                rots.append((r_out, 0.0 if d == conv else 0.3))
            if conv not in ((d + 180) % 360, d):
                r_c = self.power_rot_for(s, conv)
                if r_c is not None:
                    rots.append((r_c, 0.8))
            return [((ln, r), pen + 0.12 * ln / 1.27) for ln in STUBS for r, pen in rots]
        if t == "tap":
            (ax, ay), (bx, by) = g["wire"]["p"]
            vert = abs(ax - bx) < 1e-6
            lo, hi = (min(ay, by), max(ay, by)) if vert else (min(ax, bx), max(ax, bx))
            mid = (lo + hi) / 2
            out = []
            for k in range(-6, 7):
                v = mid + k * 1.27
                if v < lo + 1.2 or v > hi - 1.2:
                    continue
                x, y = (ax, v) if vert else (v, ay)
                for a in ((0, 180) if vert else (90, 270)):
                    out.append(((round(x, 4), round(y, 4), a), 0.1 * abs(k) + (0.05 if a in (180, 270) else 0)))
            return out or [(g["state"], 0.0)]
        if t == "cluster":
            out = []
            steps = range(-4, 5)
            for i in steps:
                for j in steps:
                    out.append(((i * 2.54, j * 2.54), 0.6 * (abs(i) + abs(j))))
            for k in (-8, -6, 6, 8):
                out.append(((k * 2.54, 0.0), 0.6 * abs(k)))
                out.append(((0.0, k * 2.54), 0.6 * abs(k)))
            if g.get("_deep"):
                for i in range(-12, 13, 4):
                    for j in range(-12, 13, 4):
                        if abs(i) > 4 or abs(j) > 4:
                            out.append(((i * 2.54, j * 2.54), 0.5 * (abs(i) + abs(j))))
            return out
        # fields
        s = g["sym"]
        dx, dy = self.sym_offset(s)
        li = self.lib_info(s["name"], s["unit"])
        if not li or not li["core"]:
            return [(g["state"], 0.0)]
        core = L.place_box(li["core"], s["x"] + dx, s["y"] + dy, s["rot"], s["mirror"])
        fa = 90 if s["rot"] in (90, 270) else 0
        ws, hs = [], []
        for p in g["fields"]:
            size = L.text_size(p)
            ws.append(L.text_width(L.display_text(str(p[2])), size[0]))
            hs.append(L.text_height(size[1]))
        n = len(hs)
        gap, lead = 0.6, 0.25
        cx, cy = (core[0] + core[2]) / 2, (core[1] + core[3]) / 2
        tot_h = sum(hs) + lead * (n - 1)
        out = [(g["state"], 0.0)]

        def stack(top_y):
            ys, y = [], top_y
            for h in hs:
                ys.append(y + h / 2)
                y += h + lead
            return ys

        big = (core[2] - core[0]) > 12 and (core[3] - core[1]) > 8
        for ddy, pen in ((0, 0.2), (-2.54, 0.35), (2.54, 0.35), (-5.08, 0.6), (5.08, 0.6)):
            ys = stack(cy - tot_h / 2 + ddy)
            out.append((tuple((core[2] + gap + w / 2, y, fa) for w, y in zip(ws, ys)), pen + (0.3 if big else 0)))
            out.append((tuple((core[0] - gap - w / 2, y, fa) for w, y in zip(ws, ys)), pen + 0.15 + (0.3 if big else 0)))
        for ddx, pen in ((0, 0.25), (-2.54, 0.4), (2.54, 0.4)):
            out.append((tuple((cx + ddx, y, fa) for y in stack(core[1] - gap - tot_h)), pen))
            out.append((tuple((cx + ddx, y, fa) for y in stack(core[3] + gap)), pen + 0.05))
            for extra in (2.54, 5.08, 7.62):
                out.append((tuple((cx + ddx, y, fa) for y in stack(core[1] - gap - tot_h - extra)), pen + 0.1 * extra))
                out.append((tuple((cx + ddx, y, fa) for y in stack(core[3] + gap + extra)), pen + 0.1 * extra + 0.05))
            if n == 2:
                out.append((((cx + ddx, core[1] - gap - hs[0] / 2, fa), (cx + ddx, core[3] + gap + hs[1] / 2, fa)),
                            pen + 0.05))
        # outside the corners: clear of pins on every side of a big IC
        for pen, top, right in ((0.5, True, False), (0.55, True, True), (0.6, False, False), (0.65, False, True)):
            ys = stack(core[1] - gap - tot_h) if top else stack(core[3] + gap)
            if right:
                out.append((tuple((core[2] + gap + w / 2, y, fa) for w, y in zip(ws, ys)), pen))
            else:
                out.append((tuple((core[0] - gap - w / 2, y, fa) for w, y in zip(ws, ys)), pen))
        return out

    def sym_offset(self, s):
        cid = s.get("_cluster")
        return self.groups[cid]["state"] if cid is not None else (0.0, 0.0)

    # ------------------------------------------------------------ legality + cost

    def stub_legal(self, gid, P, E):
        stub = (P, E)
        for k in self.points_near(seg_box(stub, 0.05)):
            if k == key(*P):
                continue
            if point_on_seg(k, stub):
                return False
        for it in self.idx.near(seg_box(stub, 0.05)):
            if it["kind"] == "wire" and it["group"] != gid:
                if point_on_seg(E, it["seg"]) or point_on_seg(P, it["seg"]):
                    return False
                if point_on_seg(it["seg"][0], stub) or point_on_seg(it["seg"][1], stub):
                    return False
        return True

    def point_legal(self, k):
        if self.points.get(k):
            return False
        for it in self.idx.near((k[0] - 0.05, k[1] - 0.05, k[0] + 0.05, k[1] + 0.05)):
            if it["kind"] == "wire" and point_on_seg(k, it["seg"]):
                return False
        return True

    def cost(self, items):
        c = 0.0
        f = self.frame
        for n, it in enumerate(items):
            bb = it["bbox"]
            if it["kind"] in ("text", "body"):
                if L.overlap(bb, self.title):
                    c += 20
                if bb[0] < f[0] or bb[1] < f[1] or bb[2] > f[2] or bb[3] > f[3]:
                    c += 20
            for o in self.idx.near(grow(bb, 0.5)):
                c += pair_cost(it, o)
            for o in items[n + 1:]:
                if o["group"] != it["group"]:
                    c += pair_cost(it, o)
        return c

    # ------------------------------------------------------------ state changes

    def _drop(self, gid):
        for iid in self.group_items.pop(gid, []):
            self.idx.remove(iid)
        g = self.groups[gid]
        for k in g.get("_pts", []):
            self.del_point(k)
        g["_pts"] = []

    def _put(self, g, items, pts):
        self.group_items[g["id"]] = [self.idx.add(it) for it in items]
        for k in pts:
            self.add_point(k)
        g["_pts"] = pts

    def place(self, g, state):
        self._drop(g["id"])
        if g["type"] == "cluster":
            s = g["sym"]
            s["_cluster"] = g["id"]
            old = g["state"]
            g["state"] = state
            items, pts, _ = self.geom(g, state)
            self._put(g, items, pts)
            ddx, ddy = state[0] - old[0], state[1] - old[1]
            for mid in g["members"]:
                m = self.groups[mid]
                m["P"] = (round(m["P0"][0] + state[0], 4), round(m["P0"][1] + state[1], 4))
                self.place(m, m["state"])
            if g["field"] is not None:
                fg = self.groups[g["field"]]
                st = tuple((x + ddx, y + ddy, a) for x, y, a in fg["state"])
                self.place(fg, st)
            return
        g["state"] = state
        items, pts, _ = self.geom(g, state)
        self._put(g, items, pts)

    def step(self, g):
        """Re-place one group at its best candidate. Returns (changed, cost)."""
        cur = g["state"]
        if g["type"] == "cluster":
            return self.step_cluster(g)
        self._drop(g["id"])
        best, best_c = cur, None
        for state, pen in self.candidates(g):
            items, pts, stub = self.geom(g, state)
            if state != cur and stub is not None and not self.stub_legal(g["id"], *stub):
                continue
            if state != cur and g["type"] == "tap" and self.points.get(pts[0]):
                continue
            c = self.cost(items) + pen - (0.05 if state == cur else 0)
            if best_c is None or c < best_c - 1e-9:
                best, best_c = state, c
        self.place(g, best)
        return best != cur, best_c or 0.0

    def pen_of(self, g, state):
        for st, pen in self.candidates(g):
            if st == state:
                return pen
        return 0.0

    def step_cluster(self, g):
        cur = g["state"]
        mids = list(g["members"]) + ([g["field"]] if g["field"] is not None else [])
        # current cost of the whole cluster decides whether a deep search is worth it
        cur_items = []
        for gid in [g["id"]] + mids:
            cur_items += [self.idx.items[i] for i in self.group_items.get(gid, [])]
        bb = None
        for it in cur_items:
            b = it["bbox"]
            bb = b if bb is None else (min(bb[0], b[0]), min(bb[1], b[1]), max(bb[2], b[2]), max(bb[3], b[3]))
        # neighbours squeezed into a second-best state (label turned sideways, ...)
        neigh = []
        if bb is not None:
            seen = set(mids) | {g["id"]}
            for it in self.idx.near(grow(bb, 22)):
                ng = self.groups.get(it["group"])
                if ng is None or ng["id"] in seen or ng["type"] not in ("label", "power"):
                    continue
                seen.add(ng["id"])
                if self.pen_of(ng, ng["state"]) > 0.9:
                    neigh.append(ng)
        for gid in [g["id"]] + mids:
            self._drop(gid)
        deep = self.cost(cur_items) > 3.5 or bool(neigh)
        g["_deep"] = deep
        for ng in neigh:
            self._drop(ng["id"])
        best, best_c, best_ms = cur, None, None
        for state, pen in self.candidates(g):
            dx, dy = state
            items, pts, _ = self.geom(g, state)
            body = list(items)
            legal = True
            if state != cur:
                for k in pts:
                    if not self.point_legal(k):
                        legal = False
                        break
            chosen = {}
            cl_pts = list(pts)
            for mid in g["members"]:
                if not legal:
                    break
                m = self.groups[mid]
                P = (round(m["P0"][0] + dx, 4), round(m["P0"][1] + dy, 4))
                opts = self.candidates(m) if deep else [(m["state"], 0.0)]
                mbest, mbest_c, mbest_items = None, None, None
                for mstate, mpen in opts:
                    mi, _mp, stub = self.geom(m, mstate, P=P)
                    if (state != cur or mstate != m["state"]) and not (
                            self.stub_legal(mid, *stub) and self.point_legal(key(*stub[1]))):
                        continue
                    if not deep:
                        mbest, mbest_items = mstate, mi
                        break
                    mc = self.cost(mi) + mpen + sum(pair_cost(x, b) for x in mi for b in body)
                    if mbest_c is None or mc < mbest_c:
                        mbest, mbest_c, mbest_items = mstate, mc, mi
                if mbest is None:
                    legal = False
                    break
                chosen[mid] = mbest
                items += mbest_items
                for it in mbest_items:
                    if it["kind"] == "wire":
                        cl_pts.append(key(*it["seg"][1]))
            if not legal:
                continue
            if g["field"] is not None:
                fg = self.groups[g["field"]]
                ddx, ddy = dx - cur[0], dy - cur[1]
                fi, _, _ = self.geom(fg, tuple((x + ddx, y + ddy, a) for x, y, a in fg["state"]))
                items += fi
            c = self.cost(items) + pen - (0.05 if state == cur else 0)
            for ng in neigh:
                nbest, nbest_c = None, None
                for nstate, npen in self.candidates(ng):
                    ni, _np, stub = self.geom(ng, nstate)
                    if nstate != ng["state"] and not self.stub_legal(ng["id"], *stub):
                        continue
                    if any(point_on_seg(stub[1], it["seg"]) for it in items if it["kind"] == "wire"):
                        continue
                    if any(point_on_seg(k, stub) for k in cl_pts):
                        continue
                    nc = self.cost(ni) + npen + sum(pair_cost(x, y) for x in ni for y in items)
                    if nbest_c is None or nc < nbest_c:
                        nbest, nbest_c = nstate, nc
                if nbest is None:
                    c += 1e6
                    break
                chosen[ng["id"]] = nbest
                c += nbest_c
            if best_c is None or c < best_c - 1e-9:
                best, best_c, best_ms = state, c, chosen
        if best_ms:
            for mid, ms in best_ms.items():
                self.groups[mid]["state"] = ms
        g["state"] = cur
        self.place(g, best)
        for ng in neigh:
            self.place(ng, ng["state"])
        return best != cur, best_c or 0.0

    def optimise(self, passes=8, seed=1, verbose=True):
        rnd = random.Random(seed)
        order = list(self.groups.values())
        for it in range(passes):
            rnd.shuffle(order)
            changed, total = 0, 0.0
            for g in order:
                ch, c = self.step(g)
                changed += ch
                total += c
            if verbose:
                print(f"  pass {it + 1}: changed {changed}, cost {total:.1f}")
            if changed == 0:
                break

    # ------------------------------------------------------------ write back

    def apply(self):
        for g in self.groups.values():
            t = g["type"]
            if t in ("label", "power"):
                ln, a = g["state"]
                P = g["P"]
                E = self.stub_end(g, ln)
                xy = L.find(L.first(g["wire"]["node"], "pts"), "xy")
                xy[0][1], xy[0][2] = P[0], P[1]
                xy[1][1], xy[1][2] = E[0], E[1]
                if t == "label":
                    lab = g["deco"]["node"]
                    set_at(lab, E[0], E[1], a)
                    set_justify(lab, ["left"] if a in (0, 90) else ["right"])
                    for p in L.find(lab, "property"):
                        set_at(p, E[0], E[1], 0)
                else:
                    s = g["deco"]
                    set_at(s["node"], E[0], E[1], a)
                    _, vpos = self.power_value(s, E, a)
                    for p in L.find(s["node"], "property"):
                        if str(p[1]) == "Value" and vpos:
                            set_at(p, vpos[0], vpos[1], vpos[2])
                            set_justify(p, [])
                        else:
                            set_at(p, E[0], E[1], L.at_of(p)[2])
            elif t == "tap":
                x, y, a = g["state"]
                lab = g["deco"]["node"]
                set_at(lab, x, y, a)
                set_justify(lab, ["left"] if a in (0, 90) else ["right"])
                for p in L.find(lab, "property"):
                    set_at(p, x, y, 0)
            elif t == "cluster" and g["state"] != (0.0, 0.0):
                dx, dy = g["state"]
                s = g["sym"]
                set_at(s["node"], s["x"] + dx, s["y"] + dy)
                fields = set()
                if g["field"] is not None:
                    fields = {id(p) for p in self.groups[g["field"]]["fields"]}
                for p in L.find(s["node"], "property"):
                    if id(p) not in fields:
                        x, y, _ = L.at_of(p)
                        set_at(p, x + dx, y + dy)
                for n in g["ncs"]:
                    x, y, _ = L.at_of(n)
                    set_at(n, x + dx, y + dy)
        for g in self.groups.values():
            if g["type"] == "fields" and g["state"] != g["orig_state"]:
                for p, st in zip(g["fields"], g["state"]):
                    set_at(p, st[0], st[1], st[2])
                    set_justify(p, [])
                node = g["sym"]["node"]
                for fa in L.find(node, "fields_autoplaced"):
                    node.remove(fa)

    def save(self, out=None):
        Path(out or self.path).write_text(sexpdata.dumps(self.data), encoding="utf-8")


def new_wire(p, q):
    return [S("wire"), [S("pts"), [S("xy"), round(p[0], 4), round(p[1], 4)], [S("xy"), round(q[0], 4), round(q[1], 4)]],
            [S("stroke"), [S("width"), 0], [S("type"), S("default")]], [S("uuid"), str(uuid.uuid4())]]


def new_junction(p):
    return [S("junction"), [S("at"), round(p[0], 4), round(p[1], 4)], [S("diameter"), 0],
            [S("color"), 0, 0, 0, 0], [S("uuid"), str(uuid.uuid4())]]


def merge_power_runs(path):
    """Adjacent pins of one part going to the same power net -> short stubs onto
    one bus wire and a single power symbol (instead of one symbol per pin)."""
    sh = Sheet(path, moves=False)
    runs = defaultdict(list)
    for g in sh.groups.values():
        if g["type"] == "power":
            net = str(prop(g["deco"]["node"], "Value")[2])
            runs[(id(g["sym"]), g["dir"], g["deco"]["name"], net)].append(g)
    n_runs, removed = 0, 0
    for (sid, d, _name, _net), gs in runs.items():
        if len(gs) < 2:
            continue
        sym = gs[0]["sym"]
        ux, uy = DIRS[d]
        along = (lambda p: p[1]) if ux else (lambda p: p[0])  # coordinate along the side
        depth = (lambda p: p[0] * ux) if ux else (lambda p: p[1] * uy)
        side = sorted([(along((ex, ey)), (ex, ey)) for _n, ex, ey, od in sym["pins"]
                       if vdir(round(od[0] / (math.hypot(*od) or 1)), round(od[1] / (math.hypot(*od) or 1))) == d])
        mine = {key(*g["P"]): g for g in gs}
        # split into runs of consecutive same-net pins with equal depth
        cur, chunks = [], []
        for _a, p in side:
            g = mine.get(key(*p))
            if g is not None and (not cur or abs(depth(cur[-1]["P"]) - depth(p)) < 0.01):
                cur.append(g)
            else:
                if len(cur) >= 2:
                    chunks.append(cur)
                cur = [g] if g is not None else []
        if len(cur) >= 2:
            chunks.append(cur)
        for chunk in chunks:
            side_as = [a for a, _p in side]
            fa_, la_ = along(chunk[0]["P"]), along(chunk[-1]["P"])
            lo_a, hi_a = min(fa_, la_), max(fa_, la_)
            gap_lo = min([lo_a - a for a in side_as if a < lo_a - 0.01], default=99)
            gap_hi = min([a - hi_a for a in side_as if a > hi_a + 0.01], default=99)
            # the power symbol goes on the end with more free room beside it
            if (gap_lo > gap_hi) == (along(chunk[-1]["P"]) > along(chunk[0]["P"])):
                chunk = list(reversed(chunk))
            Ps = [g["P"] for g in chunk]
            Bs = [(p[0] + ux * 2.54, p[1] + uy * 2.54) for p in Ps]
            Q = (Bs[-1][0] + ux * 2.54, Bs[-1][1] + uy * 2.54)
            segs = [(p, b) for p, b in zip(Ps, Bs)] + list(zip(Bs, Bs[1:])) + [(Bs[-1], Q)]
            ids = {g["id"] for g in chunk}
            allowed = set()
            for g in chunk:
                allowed |= set(g["_pts"])
            ok = True
            for seg in segs:
                for k in sh.points_near(seg_box(seg, 0.05)):
                    if k not in allowed and point_on_seg(k, seg):
                        ok = False
                for it in sh.idx.near(seg_box(seg, 0.05)):
                    if it["group"] in ids:
                        continue
                    if it["kind"] == "wire" and (L.segments_cross(seg, it["seg"]) or point_on_seg(it["seg"][0], seg)
                                                 or point_on_seg(it["seg"][1], seg)):
                        ok = False
                    elif it["kind"] == "body" and it["ref"] != sym["ref"] and seg_vs_body(seg, it):
                        ok = False
                if not ok:
                    break
            if not ok:
                continue
            keep = chunk[-1]["deco"]
            for g in chunk:
                sh.data.remove(g["wire"]["node"])
                if g["deco"] is not keep:
                    sh.data.remove(g["deco"]["node"])
                    removed += 1
            for seg in segs:
                sh.data.append(new_wire(*seg))
            for b in Bs[1:]:
                sh.data.append(new_junction(b))
            rot = sh.power_rot_for(keep, d)
            set_at(keep["node"], Q[0], Q[1], rot)
            _, vpos = sh.power_value(keep, Q, rot)
            for p in L.find(keep["node"], "property"):
                if str(p[1]) == "Value" and vpos:
                    set_at(p, vpos[0], vpos[1], vpos[2])
                    set_justify(p, [])
                else:
                    set_at(p, Q[0], Q[1], L.at_of(p)[2])
            n_runs += 1
    sh.save()
    return n_runs, removed


def merge_pairs(path):
    """Two same-name labels on facing, collinear pins -> one wire + one tap label."""
    sh = Sheet(path, moves=False)
    by_name = defaultdict(list)
    for g in sh.groups.values():
        if g["type"] == "label":
            by_name[g["deco"]["name"]].append(g)
    used, n = set(), 0
    for gs in by_name.values():
        for g1 in gs:
            for g2 in gs:
                if g1 is g2 or g1["id"] in used or g2["id"] in used:
                    continue
                if g1["sym"] is g2["sym"] or g2["dir"] != (g1["dir"] + 180) % 360:
                    continue
                ux, uy = DIRS[g1["dir"]]
                (x1, y1), (x2, y2) = g1["P"], g2["P"]
                t = (x2 - x1) * ux + (y2 - y1) * uy
                if abs((x2 - x1) * uy - (y2 - y1) * ux) > 0.01 or t < 2.5 or t > 25:
                    continue
                seg = (g1["P"], g2["P"])
                mine = {g1["id"], g2["id"]}
                allowed = {key(x1, y1), key(x2, y2)} | set(g1["_pts"]) | set(g2["_pts"])
                ok = all(k in allowed or not point_on_seg(k, seg)
                         for k in sh.points_near(seg_box(seg, 0.05)))
                if ok:
                    for it in sh.idx.near(seg_box(seg, 0.05)):
                        if it["group"] in mine:
                            continue
                        if it["kind"] == "wire" and (L.segments_cross(seg, it["seg"]) or point_on_seg(it["seg"][0], seg)
                                                     or point_on_seg(it["seg"][1], seg)):
                            ok = False
                        elif it["kind"] == "body" and it["ref"] not in (g1["sym"]["ref"], g2["sym"]["ref"]):
                            if seg_vs_body(seg, it):
                                ok = False
                        if not ok:
                            break
                if not ok:
                    continue
                used |= mine
                xy = L.find(L.first(g1["wire"]["node"], "pts"), "xy")
                xy[0][1], xy[0][2] = x1, y1
                xy[1][1], xy[1][2] = x2, y2
                sh.data.remove(g2["wire"]["node"])
                sh.data.remove(g2["deco"]["node"])
                mx, my = round((x1 + x2) / 2, 4), round((y1 + y2) / 2, 4)
                a = (g1["dir"] + 90) % 360
                lab = g1["deco"]["node"]
                set_at(lab, mx, my, a)
                set_justify(lab, ["left"] if a in (0, 90) else ["right"])
                for p in L.find(lab, "property"):
                    set_at(p, mx, my, 0)
                n += 1
    sh.save()
    return n


def main():
    for path in sys.argv[1:]:
        print(path)
        print(f"  facing label pairs merged: {merge_pairs(path)}")
        for stage in ("parts/labels", "after power-bus merge"):
            if stage != "parts/labels":
                print(f"  power runs merged (runs, symbols removed): {merge_power_runs(path)}")
            sh = Sheet(path)
            sh.optimise()
            sh.apply()
            sh.save()
    print("Now run: kicad-cli sch upgrade --force <sheet> and diff the netlist against the previous one.")


if __name__ == "__main__":
    main()
