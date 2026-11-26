"""Net-coloured assembly drawing. All locations are taken from the fabrication board."""
from colorsys import hls_to_rgb
from math import ceil
from xml.etree import ElementTree as ET


def write_preview(board, filepath):
    nets = sorted({r.net for r in board.rects if not r.net.startswith("__NC_")})
    palette = ["#a64b23", "#346db3", "#7c569e", "#167263", "#ac3e5d", "#526791",
               "#926924", "#3d828e", "#68604c", "#804b7d"]
    colors = {}
    for i, net in enumerate(nets):
        if i < len(palette):
            colors[net] = palette[i]
        else:
            rgb = hls_to_rgb((i * 0.618034) % 1, 0.37, 0.52)
            colors[net] = "#{:02x}{:02x}{:02x}".format(*(round(c * 255) for c in rgb))

    scale = 760 / max(board.width_mm, board.height_mm)
    left, top = 28, 85
    edge = left + board.width_mm * scale
    label_x = edge + 50
    parts = sorted(board.assembly_parts, key=lambda p: (p[1][1], p[1][0]))
    labels = []
    next_y = top + 20
    for ref, (x, y), value, package in parts:
        x, y = left + x * scale, top + y * scale
        label_y = max(y, next_y)
        labels.append((ref, value or "待确认", package, x, y, label_y))
        next_y = label_y + 40

    legend_y = max(top + board.height_mm * scale, next_y) + 46
    legend = list(colors.items())
    if any(r.net.startswith("__NC_") for r in board.rects):
        legend.append(("NC", "#b6c0c4"))
    name_len = max((len(name) for name, _ in legend), default=0)
    cell_width = max(110, 35 + 15 * name_len)
    text_width = max((len(ref + value + package) * 18 + 65 for ref, value, package, *_ in labels), default=0)
    width = max(label_x + text_width + 25, 645)
    cols = max(1, int((width - 2 * left) // cell_width))
    height = legend_y + 30 * ceil(len(legend) / cols) + 22
    root = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", viewBox=f"0 0 {width:.1f} {height:.1f}",
                      width=str(ceil(width)), height=str(ceil(height)),
                      attrib={"font-family":"system-ui, Microsoft YaHei, sans-serif"})
    def add(parent, tag, **attrs):
        return ET.SubElement(parent, tag, {k: str(v) for k, v in attrs.items()})
    def text(x, y, content, size, color="#273745"):
        add(root, "text", x=x, y=y, fill=color, **{"font-size":size}).text = content

    add(root, "rect", width="100%", height="100%", fill="white")
    text(left, 31, "贴片装配图  /  元件面俯视", 23)
    text(left, 57, "颜色表示网络 · 引线圆点位于两焊盘之间 · 仅供贴片对照", 14, "#506576")
    layer = add(root, "g", transform=f"translate({left} {top}) scale({scale})")
    for r in board.rects:
        add(layer, "rect", x=r.x, y=r.y, width=r.w, height=r.h, fill=colors.get(r.net, "#b6c0c4"))
    for ref, value, package, x, y, label_y in labels:
        points = f"{x},{y} {edge+8},{label_y} {label_x-8},{label_y}"
        for stroke, weight in [("white", 3.4), ("#607583", 1.2)]:
            add(root, "polyline", points=points, fill="none", stroke=stroke, **{"stroke-width":weight})
        add(root, "circle", cx=x, cy=y, r=3.6, fill="#354956", stroke="white")
        text(label_x, label_y+5, f"{ref} · {value}", 18)
        text(label_x, label_y+21, package, 12, "#596f7c")
    for i, (name, color) in enumerate(legend):
        x = left + (i % cols) * cell_width
        y = legend_y + (i // cols) * 30
        add(root, "rect", x=x, y=y-10, width=17, height=8, fill=color)
        text(x+24, y, name, 14)
    ET.ElementTree(root).write(filepath, encoding="utf-8", xml_declaration=True)
