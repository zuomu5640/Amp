#!/usr/bin/env python3
"""前後パネルの穴あけ加工図（A4 縦、原寸 1:1）を作る。

使い方: python3 hardware/gen_panel_drawing.py 出力.html
できた HTML を Chromium で PDF（A4、余白 0、倍率 100%）にする。
座標はパネルの外側から見た左下が (0, 0)、単位 mm。
"""
import sys

W, H = 112.0, 44.1          # タカチ HEN110412S のパネル
BX = (W - 99.6) / 2         # 基板の左端（前から見て）
BZ = (H - 38.6) / 2         # 内側の底
MID = 22.0

# (番号, 名前, x, y, 径, 種類)  種類: fix=この位置, fit=実物合わせ
FRONT = [
    ("1", "LED", 20 + BX, MID, 3.0, "fix"),
    ("2", "ボリューム", 56.0, MID, 7.0, "fix"),
    ("3", "電源スイッチ", 88.0, MID, 6.5, "fix"),
    ("4", "回り止め（端子が下向きのとき）", 48.5, MID, 3.0, "fit"),
    ("5", "回り止め（端子が上向きのとき）", 63.5, MID, 3.0, "fit"),
]
def rear(x):                # 基板の x（前から見て）→ 背面の外側から見た x
    return W - (x + BX)
REAR = [
    ("1", "スピーカー L−（黒）", rear(87), 29 + BZ, 8.3, "fix"),
    ("2", "スピーカー L+（赤）", rear(70), 29 + BZ, 8.3, "fix"),
    ("3", "スピーカー R−（黒）", rear(53), 29 + BZ, 8.3, "fix"),
    ("4", "スピーカー R+（赤）", rear(36), 29 + BZ, 8.3, "fix"),
    ("5", "DC ジャック", rear(88), 15 + BZ, 8.0, "fix"),
    ("6", "4.4mm ジャック", rear(11.5), 9.15 + BZ, 10.0, "fit"),
]
o = []
def line(x1, y1, x2, y2, w=.15, c="#000", d=""):
    o.append(f'<line x1="{x1:.3f}" y1="{y1:.3f}" x2="{x2:.3f}" y2="{y2:.3f}" stroke="{c}" stroke-width="{w}" stroke-dasharray="{d}"/>')
def text(x, y, s, size=3, a="start", b=""):
    o.append(f'<text x="{x:.3f}" y="{y:.3f}" font-size="{size}" text-anchor="{a}" font-weight="{b}">{s}</text>')

def panel(title, holes, ox, oy):
    text(ox, oy - 4, title, 4, b="bold")
    text(ox + W / 2, oy - .8, "↑ 上", 2.6, "middle")
    o.append(f'<rect x="{ox}" y="{oy}" width="{W}" height="{H}" fill="none" stroke="#000" stroke-width=".2"/>')
    for n, name, x, y, d, k in holes:
        cx, cy, r = ox + x, oy + H - y, d / 2
        dash = "1 .7" if k == "fit" else ""
        o.append(f'<circle cx="{cx:.3f}" cy="{cy:.3f}" r="{r}" fill="none" stroke="#000" stroke-width=".2" stroke-dasharray="{dash}"/>')
        e = r + 1.2
        line(cx - e, cy, cx + e, cy, .1); line(cx, cy - e, cx, cy + e, .1)
        text(cx + r * .7 + .7, cy - r * .7 - .7, n, 3, b="bold")
    y = oy + H + 7
    cols = (0, 9, 72, 92, 112)
    for c, s in zip(cols, ("番号", "部品", "左から", "下から", "穴径")):
        text(ox + c, y, s, 2.8, b="bold")
    line(ox, y + 1.2, ox + 150, y + 1.2)
    for n, name, x, yy, d, k in holes:
        y += 4.8
        for c, s in zip(cols, (n, name, f"{x:.1f}", f"{yy:.1f}", f"φ{d:.1f}" + ("　実物合わせ" if k == "fit" else ""))):
            text(ox + c, y, s, 3)

panel("前面パネル（外側から見た図）", FRONT, 25, 32)
panel("背面パネル（外側＝後ろから見た図）", REAR, 25, 130)
text(25, 17, "Amp パネル穴あけ加工図　原寸 1:1　単位 mm", 5, b="bold")
text(25, 22.5, "タカチ HEN110412S、アルミ t2.0。寸法は外側から見た左下の角から穴の中心まで。", 3)
y = 226
line(25, y, 125, y, .3)
for i in range(11):
    line(25 + i * 10, y - (3 if i % 5 == 0 else 1.8), 25 + i * 10, y, .2)
text(128, y, "ものさしで 100mm か確かめる", 3)
for i, s in enumerate((
    "・印刷は「実際のサイズ（100%）」で。「用紙に合わせる」は使わない。枠がパネルと重なることも確かめる。",
    "・破線の穴は、先にあけない。",
    "・背面 6：ジャックを付けた基板をいちばん下の溝に差し、ジャックの口に合わせて位置を決める。",
    "・前面 4・5：ボリュームを仮付けし、端子が基板に当たらない向きを決めてから、どちらか片方だけあける。",
    "・スピーカー端子は φ8 であけ、きつければやすりで広げる。φ2〜3 の下穴から少しずつ広げる。",
)):
    text(25, 235 + i * 5.2, s, 3)
open(sys.argv[1], "w", encoding="utf-8").write(
    '<!doctype html><meta charset="utf-8"><style>@page{size:210mm 297mm;margin:0}body{margin:0}svg{display:block}'
    'text{font-family:"Noto Sans CJK JP","IPAGothic","IPAPGothic",sans-serif}</style>'
    '<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="296.9mm" viewBox="0 0 210 296.9">' + "".join(o) + "</svg>")
