#!/usr/bin/env python3
"""完成後の外観図（前面・背面）を HTML（SVG）で作る。

使い方: python3 hardware/gen_appearance.py 出力.html
穴の位置は gen_panel_drawing.py と同じ。部品の大きさはメーカー図面から。
LED リング・スイッチの形・ゴム足の位置は目安。
"""
import importlib.util
import os
import sys

out = sys.argv[1]
here = os.path.dirname(os.path.abspath(__file__))
sys.argv[1] = os.devnull
spec = importlib.util.spec_from_file_location("panel", os.path.join(here, "gen_panel_drawing.py"))
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)
W, H = P.W, P.H
o = []
def circ(x, y, d, fill, st="#555", w=.25):
    o.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{d/2}" fill="{fill}" stroke="{st}" stroke-width="{w}"/>')
def rect(x, y, w, h, fill, r=0, st="#555"):
    o.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{st}" stroke-width=".25"/>')
def line(x1, y1, x2, y2, c="#555", w=.25):
    o.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{c}" stroke-width="{w}"/>')
def text(x, y, s, size=3.2, a="middle", b=""):
    o.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{a}" font-weight="{b}">{s}</text>')
def case(ox, oy):
    for x in (ox + 8, ox + W - 18):
        rect(x, oy + H, 10, 3, "#333", .5)
    rect(ox, oy, W, H, "#dfe1e3", .6)
    for x in (6.2, W - 6.2):
        for y in (4.3, H - 4.3):
            circ(ox + x, oy + y, 5.5, "#c9ccce"); line(ox+x-1.3, oy+y, ox+x+1.3, oy+y); line(ox+x, oy+y-1.3, ox+x, oy+y+1.3)

OX, FY, RY = 24, 24, 106
text(OX, FY - 9, "前面", 5, "start", "bold")
case(OX, FY)
f = {n: (OX + x, FY + H - y) for n, _, x, y, _, _ in P.FRONT}
x, y = f["1"]; circ(x, y, 5, "#aaa"); circ(x, y, 2.9, "#e02b20")
x, y = f["2"]; circ(x, y, 30, "#c4c7ca", "#444", .35); circ(x, y, 27, "#d6d9db", "#888")
x, y = f["3"]; circ(x, y, 9.5, "#b5b8ba"); circ(x, y, 6.3, "#999"); rect(x - 1.3, y - 9, 2.6, 9.5, "#e8e8e8", 1.3)
for n, s in (("1", "電源 LED"), ("2", "音量"), ("3", "電源スイッチ")):
    line(f[n][0], FY + H + .5, f[n][0], FY + H + 5); text(f[n][0], FY + H + 9, s)
text(OX + W / 2, FY - 3, "幅 112mm", 3)
text(OX - 2, FY + H / 2, "44.1", 3, "end")

text(OX, RY - 17, "背面（後ろから見た図）", 5, "start", "bold")
case(OX, RY)
r = {n: (OX + x, RY + H - y) for n, _, x, y, _, _ in P.REAR}
for n, s, c in (("1", "L−", "#2b2b2b"), ("2", "L+", "#c8281e"), ("3", "R−", "#2b2b2b"), ("4", "R+", "#c8281e")):
    x, y = r[n]; circ(x, y, 12.8, c, "#111"); circ(x, y, 7, c, "#ddd"); circ(x, y, 3.9, "#d8b75a")
    line(x, y - 6.6, x, RY - 3); text(x, RY - 4, s, 3.6, b="bold")
text((r["1"][0] + r["2"][0]) / 2, RY - 9, "左スピーカー", 3.2)
text((r["3"][0] + r["4"][0]) / 2, RY - 9, "右スピーカー", 3.2)
x, y = r["5"]; circ(x, y, 10, "#2b2b2b", "#111"); circ(x, y, 5.5, "#777"); circ(x, y, 2, "#ddd")
line(x, y + 5.2, x, RY + H + 5); text(x, RY + H + 9, "DC 24V（AC アダプタ）")
x, y = r["6"]; circ(x, y, 10, "#444", "#333"); circ(x, y, 6.5, "#222", "#bbb"); circ(x, y, 4.4, "#000", "#888")
line(x, y + 5.2, x, RY + H + 5); text(x, RY + H + 9, "4.4mm 入力（BlackPearl）")
text(OX + W / 2, RY + H + 17, "奥行きは 120mm（つまみ・端子を除く）。LED リングとスイッチの形、ゴム足の位置は目安。", 2.8)
open(out, "w", encoding="utf-8").write(
    '<!doctype html><meta charset="utf-8"><style>body{margin:0;background:#fff}'
    'text{font-family:"Noto Sans CJK JP","IPAGothic","WenQuanYi Zen Hei",sans-serif;fill:#111}</style>'
    '<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="1197" viewBox="0 0 160 171">' + "".join(o) + "</svg>")
