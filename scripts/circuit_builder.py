"""
1:1 Real-Millimeter Single-Layer Flexible Circuit SVG Builder
for Liquid-Metal Pressure-Activation & Hatch-Fill Dispensing Platforms.

All conductive elements are emitted strictly as closed solid-filled <rect>
primitives (fill="#000000" stroke="none") with mandatory BFS connectivity
and pairwise clearance DRC verification before export.
"""

from collections import deque
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass
class RectItem:
    net: str
    rect_id: str
    x: float
    y: float
    w: float
    h: float


class CircuitBoard:
    def __init__(self, width_mm: float, height_mm: float, title: str = ""):
        self.width_mm = float(width_mm)
        self.height_mm = float(height_mm)
        self.title = title
        self.rects: List[RectItem] = []
        self.assembly_parts = []
        self._nc_counter = 0
        self._id_counter = 0

    def _next_id(self, prefix: str) -> str:
        self._id_counter += 1
        return f"{prefix}_{self._id_counter}"

    def _normalize_net(self, net: Optional[str]) -> str:
        if net is None or net.upper() == "NC":
            self._nc_counter += 1
            return f"__NC_{self._nc_counter}"
        return net

    def add_rect(
        self,
        net: Optional[str],
        x: float,
        y: float,
        w: float,
        h: float,
        rect_id: Optional[str] = None,
    ) -> RectItem:
        """Add a solid rectangle defined by top-left (x, y) and size (w, h) in mm."""
        assert w > 0 and h > 0, f"Width and height must be positive: w={w}, h={h}"
        norm_net = self._normalize_net(net)
        rid = rect_id or self._next_id(norm_net.strip("_"))
        item = RectItem(norm_net, rid, round(x, 4), round(y, 4), round(w, 4), round(h, 4))
        self.rects.append(item)
        return item

    def add_pad(
        self,
        net: Optional[str],
        cx: float,
        cy: float,
        w: float,
        h: float,
        pad_id: Optional[str] = None,
    ) -> Tuple[float, float]:
        """Add a solid rectangular pad centered at (cx, cy). Returns (cx, cy)."""
        self.add_rect(net, cx - w / 2.0, cy - h / 2.0, w, h, rect_id=pad_id)
        return (cx, cy)

    def route_ortho(
        self,
        net: str,
        points: List[Tuple[float, float]],
        width: float,
        prefix: Optional[str] = None,
    ) -> None:
        """
        Route an orthogonal Manhattan trace through centerline waypoints [(x0, y0), ...].
        Each segment is extended by width/2 at both ends so 90-degree corners overlap cleanly.
        """
        assert len(points) >= 2, "route_ortho requires at least 2 waypoints"
        hw = width / 2.0
        tag = prefix or net
        for idx in range(len(points) - 1):
            x1, y1 = points[idx]
            x2, y2 = points[idx + 1]
            dx = abs(x2 - x1)
            dy = abs(y2 - y1)
            if dx < 1e-6 and dy < 1e-6:
                continue
            if dy < 1e-6:  # Horizontal segment
                x_min = min(x1, x2) - hw
                seg_w = dx + width
                self.add_rect(net, x_min, y1 - hw, seg_w, width, rect_id=f"{tag}_H{idx+1}")
            elif dx < 1e-6:  # Vertical segment
                y_min = min(y1, y2) - hw
                seg_h = dy + width
                self.add_rect(net, x1 - hw, y_min, width, seg_h, rect_id=f"{tag}_V{idx+1}")
            else:
                raise ValueError(
                    f"Non-orthogonal segment in net '{net}': ({x1}, {y1}) -> ({x2}, {y2}). "
                    "Use strictly horizontal or vertical waypoints."
                )

    # ------------------------------------------------------------------
    # Standard Component Footprints (Top View, SVG Y increases downward)
    # ------------------------------------------------------------------

    def add_qfn24(
        self,
        cx: float,
        cy: float,
        pin_nets: Optional[Dict[int, Optional[str]]] = None,
        pad_w: float = 0.20,
        pad_l: float = 0.55,
        pitch: float = 0.50,
        row_offset: float = 1.90,
        prefix: str = "U1",
    ) -> Dict[int, Tuple[float, float]]:
        """
        Add a 4x4 mm QFN-24 footprint (0.50 mm pitch, 6 pins per side, top view).
        Pin numbering (CCW from top of left edge, matching MPU-6050):
          Left   (top->bottom): 1..6
          Bottom (left->right): 7..12
          Right  (bottom->top): 13..18
          Top    (right->left): 19..24
        Returns {pin_number: (pad_cx, pad_cy)}.
        """
        pin_nets = pin_nets or {}
        offsets = [(-2.5 + i) * pitch for i in range(6)]
        pin_centers: Dict[int, Tuple[float, float]] = {}

        # Left side: Pins 1..6 (top to bottom)
        for i, dy in enumerate(offsets):
            p = 1 + i
            px, py = cx - row_offset, cy + dy
            self.add_pad(pin_nets.get(p), px, py, pad_l, pad_w, f"{prefix}_P{p}")
            pin_centers[p] = (px, py)

        # Bottom side: Pins 7..12 (left to right)
        for i, dx in enumerate(offsets):
            p = 7 + i
            px, py = cx + dx, cy + row_offset
            self.add_pad(pin_nets.get(p), px, py, pad_w, pad_l, f"{prefix}_P{p}")
            pin_centers[p] = (px, py)

        # Right side: Pins 13..18 (bottom to top)
        for i, dy in enumerate(reversed(offsets)):
            p = 13 + i
            px, py = cx + row_offset, cy + dy
            self.add_pad(pin_nets.get(p), px, py, pad_l, pad_w, f"{prefix}_P{p}")
            pin_centers[p] = (px, py)

        # Top side: Pins 19..24 (right to left)
        for i, dx in enumerate(reversed(offsets)):
            p = 19 + i
            px, py = cx + dx, cy - row_offset
            self.add_pad(pin_nets.get(p), px, py, pad_w, pad_l, f"{prefix}_P{p}")
            pin_centers[p] = (px, py)

        return pin_centers

    def add_lga14(
        self,
        cx: float,
        cy: float,
        pin_nets: Optional[Dict[int, Optional[str]]] = None,
        pad_w: float = 0.22,
        pad_l: float = 0.55,
        pitch: float = 0.50,
        row_x: float = 1.15,
        row_y: float = 1.40,
        prefix: str = "U1",
    ) -> Dict[int, Tuple[float, float]]:
        """
        Add a 2.5x3.0 mm LGA-14 footprint (0.50 mm pitch, e.g. LSM6DS3TR-C / QMI8658C).
        Top view CCW: Left 1..4 (top->bottom), Bottom 5..7 (left->right),
        Right 8..11 (bottom->top), Top 12..14 (right->left).
        """
        pin_nets = pin_nets or {}
        off4 = [(-1.5 + i) * pitch for i in range(4)]
        off3 = [(-1.0 + i) * pitch for i in range(3)]
        pin_centers: Dict[int, Tuple[float, float]] = {}

        for i, dy in enumerate(off4):
            p = 1 + i
            px, py = cx - row_x, cy + dy
            self.add_pad(pin_nets.get(p), px, py, pad_l, pad_w, f"{prefix}_P{p}")
            pin_centers[p] = (px, py)

        for i, dx in enumerate(off3):
            p = 5 + i
            px, py = cx + dx, cy + row_y
            self.add_pad(pin_nets.get(p), px, py, pad_w, pad_l, f"{prefix}_P{p}")
            pin_centers[p] = (px, py)

        for i, dy in enumerate(reversed(off4)):
            p = 8 + i
            px, py = cx + row_x, cy + dy
            self.add_pad(pin_nets.get(p), px, py, pad_l, pad_w, f"{prefix}_P{p}")
            pin_centers[p] = (px, py)

        for i, dx in enumerate(reversed(off3)):
            p = 12 + i
            px, py = cx + dx, cy - row_y
            self.add_pad(pin_nets.get(p), px, py, pad_w, pad_l, f"{prefix}_P{p}")
            pin_centers[p] = (px, py)

        return pin_centers

    def add_oesip14(
        self,
        cx: float,
        cy: float,
        pin_nets: Optional[Dict[int, Optional[str]]] = None,
        pad_w: float = 1.20,
        pad_h: float = 0.44,
        pitch: float = 0.80,
        col_offset: float = 1.60,
        prefix: str = "U1",
    ) -> Dict[int, Tuple[float, float]]:
        """
        Add a 14-pin OESIP footprint (MAX30102, 5.6x3.3 mm, 0.80 mm pitch, top view).
        Left column: Pin 1..7 (top->bottom). Right column: Pin 14..8 (top->bottom).
        """
        pin_nets = pin_nets or {}
        offsets = [(-3.0 + i) * pitch for i in range(7)]
        pin_centers: Dict[int, Tuple[float, float]] = {}

        for i, dy in enumerate(offsets):
            p_left = 1 + i
            px_l, py = cx - col_offset, cy + dy
            self.add_pad(pin_nets.get(p_left), px_l, py, pad_w, pad_h, f"{prefix}_P{p_left}")
            pin_centers[p_left] = (px_l, py)

            p_right = 14 - i
            px_r = cx + col_offset
            self.add_pad(pin_nets.get(p_right), px_r, py, pad_w, pad_h, f"{prefix}_P{p_right}")
            pin_centers[p_right] = (px_r, py)

        return pin_centers

    def add_sop8(
        self,
        cx: float,
        cy: float,
        pin_nets: Optional[Dict[int, Optional[str]]] = None,
        pad_w: float = 1.40,
        pad_h: float = 0.60,
        pitch: float = 1.27,
        col_offset: float = 2.60,
        prefix: str = "U1",
    ) -> Dict[int, Tuple[float, float]]:
        """Add an 8-pin SOP/SOIC footprint (1.27 mm pitch, top view). Left 1..4, Right 8..5."""
        pin_nets = pin_nets or {}
        offsets = [(-1.5 + i) * pitch for i in range(4)]
        pin_centers: Dict[int, Tuple[float, float]] = {}

        for i, dy in enumerate(offsets):
            p_l = 1 + i
            px_l, py = cx - col_offset, cy + dy
            self.add_pad(pin_nets.get(p_l), px_l, py, pad_w, pad_h, f"{prefix}_P{p_l}")
            pin_centers[p_l] = (px_l, py)

            p_r = 8 - i
            px_r = cx + col_offset
            self.add_pad(pin_nets.get(p_r), px_r, py, pad_w, pad_h, f"{prefix}_P{p_r}")
            pin_centers[p_r] = (px_r, py)

        return pin_centers

    def add_0603(
        self,
        cx: float,
        cy: float,
        net1: Optional[str],
        net2: Optional[str],
        orientation: str = "H",
        pad_size: float = 0.80,
        gap: float = 0.80,
        prefix: str = "C1",
        value: Optional[str] = None,
    ) -> Dict[str, Tuple[float, float]]:
        """
        Add a 0603 passive footprint (0.80 x 0.80 mm pads, 0.80 mm inner gap).
        orientation='H': p1=left, p2=right. orientation='V': p1=top, p2=bottom.
        """
        half_span = (pad_size + gap) / 2.0
        if orientation.upper() == "H":
            p1 = self.add_pad(net1, cx - half_span, cy, pad_size, pad_size, f"{prefix}_1")
            p2 = self.add_pad(net2, cx + half_span, cy, pad_size, pad_size, f"{prefix}_2")
        else:
            p1 = self.add_pad(net1, cx, cy - half_span, pad_size, pad_size, f"{prefix}_1")
            p2 = self.add_pad(net2, cx, cy + half_span, pad_size, pad_size, f"{prefix}_2")
        self.label_part(prefix, p1, p2, value, "0603")
        return {"p1": p1, "p2": p2}

    def label_part(self, ref, pad1, pad2, value, package):
        """Register a two-pad part from its actual pad centres for the assembly preview."""
        center = ((pad1[0] + pad2[0]) / 2, (pad1[1] + pad2[1]) / 2)
        self.assembly_parts.append((ref, center, value, package))

    def export_assembly_preview(self, filepath):
        """Render net colours and placement values to a separate assembly SVG."""
        if __package__:
            from .assembly_preview import write_preview
        else:
            from assembly_preview import write_preview
        write_preview(self, filepath)

    def add_clip_pads(
        self,
        x_center: float,
        y_first: float,
        pin_nets: List[Optional[str]],
        pitch: float = 2.54,
        pad_w: float = 2.50,
        pad_h: float = 1.50,
        prefix: str = "J1",
    ) -> Dict[int, Tuple[float, float]]:
        """Add a vertical column of external clip / 2.54 mm header pads. Returns {1..N: (cx, cy)}."""
        pads: Dict[int, Tuple[float, float]] = {}
        for i, net in enumerate(pin_nets):
            cy = y_first + i * pitch
            pads[i + 1] = self.add_pad(net, x_center, cy, pad_w, pad_h, f"{prefix}_P{i+1}")
        return pads

    def add_fpc_connector(
        self,
        cx: float,
        y_top: float,
        pin_nets: List[Optional[str]],
        pitch: float = 1.00,
        finger_w: float = 0.50,
        finger_h: float = 3.00,
        prefix: str = "FPC",
    ) -> Dict[int, Tuple[float, float]]:
        """Add a horizontal row of FPC fingers centered at cx. Returns {1..N: (fx, y_top)}."""
        n = len(pin_nets)
        x_start = cx - ((n - 1) * pitch) / 2.0
        pins: Dict[int, Tuple[float, float]] = {}
        for i, net in enumerate(pin_nets):
            fx = x_start + i * pitch
            self.add_rect(net, fx - finger_w / 2.0, y_top, finger_w, finger_h, f"{prefix}_P{i+1}")
            pins[i + 1] = (fx, y_top)
        return pins

    # ------------------------------------------------------------------
    # Mandatory DRC Verification & 1:1 SVG Export
    # ------------------------------------------------------------------

    @staticmethod
    def _rect_distance(a: RectItem, b: RectItem) -> float:
        dx = max(0.0, max(a.x - (b.x + b.w), b.x - (a.x + a.w)))
        dy = max(0.0, max(a.y - (b.y + b.h), b.y - (a.y + a.h)))
        return (dx * dx + dy * dy) ** 0.5

    def run_drc(self, min_clearance: float = 0.25, strict: bool = True) -> dict:
        """Run BFS connectivity check per net and pairwise clearance DRC across all nets."""
        nets_map: Dict[str, List[RectItem]] = {}
        for r in self.rects:
            nets_map.setdefault(r.net, []).append(r)

        disconnected = []
        for net, items in nets_map.items():
            if net.startswith("__NC_"):
                continue
            vis = {0}
            q = deque([0])
            while q:
                u = q.popleft()
                for v in range(len(items)):
                    if v not in vis and self._rect_distance(items[u], items[v]) <= 1e-6:
                        vis.add(v)
                        q.append(v)
            if len(vis) != len(items):
                disconnected.append((net, len(vis), len(items)))

        min_clr = float("inf")
        min_pair = None
        violations = []
        n = len(self.rects)
        for i in range(n):
            r1 = self.rects[i]
            for j in range(i + 1, n):
                r2 = self.rects[j]
                if r1.net == r2.net:
                    continue
                d = self._rect_distance(r1, r2)
                if d < min_clr:
                    min_clr = d
                    min_pair = (r1.net, r1.rect_id, r2.net, r2.rect_id, round(d, 4))
                if d < min_clearance - 1e-6:
                    violations.append((r1.net, r1.rect_id, r2.net, r2.rect_id, round(d, 4)))

        min_x = min(r.x for r in self.rects)
        min_y = min(r.y for r in self.rects)
        max_x = max(r.x + r.w for r in self.rects)
        max_y = max(r.y + r.h for r in self.rects)

        report = {
            "total_rects": n,
            "active_nets": sorted(k for k in nets_map if not k.startswith("__NC_")),
            "disconnected": disconnected,
            "min_clearance_mm": round(min_clr, 4),
            "min_clearance_pair": min_pair,
            "violations": violations,
            "bbox_mm": (round(min_x, 3), round(min_y, 3), round(max_x, 3), round(max_y, 3)),
            "active_size_mm": (round(max_x - min_x, 3), round(max_y - min_y, 3)),
        }

        if strict and (disconnected or violations):
            msg = []
            if disconnected:
                msg.append(f"Disconnected nets: {disconnected}")
            if violations:
                msg.append(f"Clearance violations (<{min_clearance} mm): {violations[:10]}")
            raise RuntimeError("DRC FAILED! " + " | ".join(msg))
        return report

    def export_svg(
        self,
        filepath: str,
        comments: Optional[List[str]] = None,
        run_drc_first: bool = True,
        min_clearance: float = 0.25,
    ) -> dict:
        """Verify DRC and export a 1:1 millimeter closed-rect SVG."""
        report = self.run_drc(min_clearance=min_clearance, strict=run_drc_first)
        lines = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width_mm:.2f}mm" '
            f'height="{self.height_mm:.2f}mm" viewBox="0 0 {self.width_mm:.2f} {self.height_mm:.2f}">'
        ]
        if self.title:
            lines.append(f"  <!-- {self.title} -->")
        for c in (comments or []):
            lines.append(f"  <!-- {c} -->")
        lines.append('  <g fill="#000000" stroke="none">')

        # Group output cleanly by net
        grouped: Dict[str, List[RectItem]] = {}
        for r in self.rects:
            key = "NC_ANCHORS" if r.net.startswith("__NC_") else r.net
            grouped.setdefault(key, []).append(r)

        for net_name, items in grouped.items():
            lines.append(f"    <!-- Net: {net_name} -->")
            for r in items:
                lines.append(
                    f'    <rect id="{r.rect_id}" x="{r.x:.3f}" y="{r.y:.3f}" '
                    f'width="{r.w:.3f}" height="{r.h:.3f}"/>'
                )
        lines.append("  </g>")
        lines.append("</svg>")

        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        return report
