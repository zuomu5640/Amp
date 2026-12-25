#!/usr/bin/env python3
"""前面・背面パネルの加工図（A4、1 枚目が原寸の型紙、2 枚目が寸法図）を作る。

使い方: python3 hardware/gen_panel.py   （要 reportlab、IPA ゴシック、pdftoppm）
出力:   hardware/print/panel_1to1.pdf、docs/panel-template.png、docs/panel-drawing.png

座標はパネルの外から見て、左下の角が原点（mm）。根拠は docs/wiring.md 6 章。
"""
import math
import subprocess
from pathlib import Path

from reportlab.lib.colors import HexColor, black, white
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "hardware/print/panel_1to1.pdf"
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"

W, H = 112.0, 44.1            # パネル（タカチ HEN110412 図面 3/3）
SCREW = (6.2, 4.25)           # 四隅のねじ穴の中心（同図面のベクトルから読み取り）
BOARD_X0 = (W - 99.6) / 2     # 基板の左端（前から見て）
FLOOR, CEIL = 2.75, 41.35     # 内側の底・天井の高さ
GROOVE = (11.05, 13.04)       # 1.6mm の基板が入るいちばん下の溝（同図面 2/3 の断面から読み取り）
BOARD_TOP = (GROOVE[0] + 1.6, GROOVE[1])   # 基板の上面。溝の遊びの分の幅がある
J4_Y = round(BOARD_TOP[0] + 3.25, 1)       # ジャックの中心は基板の上面 +3.25


def rear(board_x):
    """基板の x（前から見て）→ 背面パネルを外から見た x"""
    return round(W - (BOARD_X0 + board_x), 1)


# 名前, x, y, 穴径, 外側の部品径, 内側の部品径, 実物合わせか
FRONT = [
    ("LED", 26.2, 22.05, 3.0, 5.0, 5.0, False),
    ("ボリューム", 56.0, 22.05, 7.0, 30.0, 16.0, False),
    ("回り止め", 63.5, 22.05, 3.0, 0, 0, False),
    ("電源スイッチ", 88.2, 22.05, 6.5, 8.0, 13.0, False),
]
REAR = [
    ("L−（黒）", rear(87), 31.75, 8.3, 12.8, 11.2, False),
    ("L＋（赤）", rear(70), 31.75, 8.3, 12.8, 11.2, False),
    ("R−（黒）", rear(53), 31.75, 8.3, 12.8, 11.2, False),
    ("R＋（赤）", rear(36), 31.75, 8.3, 12.8, 11.2, False),
    ("DC ジャック", 27.3, 20.0, 8.0, 10.0, 11.6, False),
    ("4.4mm ジャック", rear(11.5), J4_Y, 10.0, 0, 9.9, True),
]


def check():
    """部品どうし・ねじ・天井・基板との当たりを調べる"""
    for label, holes in (("前面", FRONT), ("背面", REAR)):
        parts = [h for h in holes if h[0] != "回り止め"]
        for i, a in enumerate(parts):
            for sx in (SCREW[0], W - SCREW[0]):
                for sy in (SCREW[1], H - SCREW[1]):
                    gap = math.hypot(a[1] - sx, a[2] - sy) - max(a[3], a[4]) / 2 - 3.33
                    assert gap > 1, (label, a[0], "ねじ", gap)
            assert a[2] + a[5] / 2 < CEIL - 1, (a[0], "天井")
            if not a[6]:
                gap = a[2] - a[5] / 2 - BOARD_TOP[1]
                print(f"{label} {a[0]}: 基板の上面との すき間 {gap:.1f}mm 以上")
                assert gap > 0.9, (a[0], "基板")
            for b in parts[i + 1:]:
                d = math.hypot(a[1] - b[1], a[2] - b[2])
                gap = d - max(a[4] + b[4], a[5] + b[5], a[3] + b[3]) / 2
                print(f"{label} {a[0]} – {b[0]}: すき間 {gap:.1f}mm")
                assert gap > 1.5, (a[0], b[0], gap)


INK, GREY, RED, BLUE = black, HexColor("#8a8a8a"), HexColor("#c02020"), HexColor("#1f5fa8")


class Sheet:
    def __init__(self, c, ox, oy, s):
        self.c, self.ox, self.oy, self.s = c, ox, oy, s

    def p(self, x, y):
        return (self.ox + x * self.s) * mm, (self.oy + y * self.s) * mm

    def line(self, x0, y0, x1, y1, color=INK, w=0.2, dash=()):
        self.c.setStrokeColor(color); self.c.setLineWidth(w * mm); self.c.setDash(*dash)
        self.c.line(*self.p(x0, y0), *self.p(x1, y1)); self.c.setDash()

    def circle(self, x, y, d, color=INK, w=0.25, dash=()):
        self.c.setStrokeColor(color); self.c.setLineWidth(w * mm); self.c.setDash(*dash)
        self.c.circle(*self.p(x, y), d / 2 * self.s * mm); self.c.setDash()

    def text(self, x, y, t, size=8, color=INK, align="c", bg=False):
        px, py = self.p(x, y)
        tw = pdfmetrics.stringWidth(t, "JP", size)
        x0 = px - {"l": 0, "c": tw / 2, "r": tw}[align]
        if bg:
            self.c.setFillColor(white); self.c.rect(x0 - 1, py - 1.5, tw + 2, size + 1, 0, 1)
        self.c.setFillColor(color); self.c.setFont("JP", size); self.c.drawString(x0, py, t)

    def panel(self, holes, parts):
        self.c.setStrokeColor(INK); self.c.setLineWidth(0.25 * mm)
        self.c.roundRect(*self.p(0, 0), W * self.s * mm, H * self.s * mm, self.s * mm)
        for x in (SCREW[0], W - SCREW[0]):
            for y in (SCREW[1], H - SCREW[1]):
                self.circle(x, y, 3.3, GREY, 0.15); self.circle(x, y, 6.65, GREY, 0.15)
        for n, x, y, d, do, di, fit in holes:
            col = RED if fit else INK
            if parts and do:
                self.circle(x, y, do, BLUE, 0.12, ([2, 2],))
            self.circle(x, y, d, col, 0.25, ([3, 2],) if fit else ())
            r = d / 2 + 1.5
            self.line(x - r, y, x + r, y, col, 0.1); self.line(x, y - r, x, y + r, col, 0.1)


def fmt(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def page_template(c):
    c.setFont("JP", 13); c.drawString(20 * mm, 280 * mm, "アンプ パネル加工図 1/2 ： 原寸の型紙（1:1、外から見た図）")
    c.setFont("JP", 8.5); c.setFillColor(INK)
    for i, t in enumerate((
        "印刷は「実際のサイズ」「100%」で。下の目盛りが定規で 100mm になっているか確かめてから切り抜いて貼る。",
        "十字の中心をポンチで打つ。灰色の丸は、もともとあるねじ穴（位置合わせに使う）。",
        "赤い破線（4.4mm ジャック）は目安。基板を溝に差し、ジャックの位置を実物で写してからあける。",
    )):
        c.drawString(20 * mm, (272 - 5.5 * i) * mm, t)
    y = 247
    c.setLineWidth(0.2 * mm); c.line(49 * mm, y * mm, 149 * mm, y * mm)
    for i in range(11):
        c.line((49 + 10 * i) * mm, y * mm, (49 + 10 * i) * mm, (y - (4 if i % 5 == 0 else 2.5)) * mm)
    c.setFont("JP", 8); c.drawCentredString(99 * mm, (y + 1.5) * mm, "100mm")
    for title, holes, oy in (("前面パネル（外から見る）", FRONT, 175), ("背面パネル（外から見る）", REAR, 105)):
        s = Sheet(c, 49, oy, 1)
        s.text(0, H + 3, title, 10, align="l"); s.text(W / 2, H + 3, "↑ 上", 9)
        s.panel(holes, False)
        for n, x, y, d, do, di, fit in holes:
            if n == "回り止め":
                s.text(x + 2.5, y + 2.2, "φ3", 6, align="l")
            elif y > 30:
                s.text(x, y + d / 2 + 2.2, f"{n[:2]} φ{fmt(d)}", 6)
            else:
                s.text(x, y - d / 2 - 4.2, f"{n} φ{fmt(d)}", 6, RED if fit else INK)
    c.setFont("JP", 8.5); c.setFillColor(INK)
    for i, t in enumerate((
        "あける順番：φ3 の下穴 → ステップドリルで広げる → 裏表のバリを取る。",
        "φ8.3 は φ8 であけ、スピーカー端子が入らなければ やすりか φ9 で広げる。φ6.5 は φ6 から やすりで広げる。",
        "前面の裏側は、ボリュームとスイッチの穴のまわり φ12 のアルマイトをはがす（ケースの GND、docs/wiring.md 7 章）。",
        "回り止めの穴は、ボリュームを当てて突起の位置を確かめてからあける（端子が上を向く向き）。",
    )):
        c.drawString(20 * mm, (90 - 5.5 * i) * mm, t)
    c.showPage()


def page_dims(c):
    c.setFont("JP", 13); c.drawString(20 * mm, 280 * mm, "アンプ パネル加工図 2/2 ： 寸法図（1.4:1、外から見た図、単位 mm）")
    c.setFont("JP", 8.5)
    c.drawString(20 * mm, 273 * mm, "数字はパネルの左端・下端から穴の中心まで。青い破線は外側に付く部品の大きさ。アルミ板 t2.0。")
    for title, holes, oy in (("前面パネル", FRONT, 178), ("背面パネル", REAR, 80)):
        s = Sheet(c, 24, oy, 1.4)
        s.text(0, H + 14, title, 11, align="l")
        s.panel(holes, True)
        for n, x, y, d, do, di, fit in holes:          # 横の位置
            col = RED if fit else INK
            s.line(x, y + d / 2 + 1.5, x, H + 4, GREY, 0.08)
            s.text(x, H + 5, fmt(x), 8.5, col)
        for y in sorted({h[2] for h in holes}):        # 高さ
            col = RED if any(h[6] and h[2] == y for h in holes) else INK
            xs = max(h[1] + h[3] / 2 for h in holes if h[2] == y)
            s.line(xs + 1.5, y, W + 3, y, GREY, 0.08)
            s.text(W + 4, y - 1, fmt(y), 8.5, col, "l")
        for y0, t in ((-5, fmt(W)),):                  # 外形
            s.line(0, -1, 0, y0 - 1, GREY, 0.08); s.line(W, -1, W, y0 - 1, GREY, 0.08)
            s.line(0, y0, W, y0, INK, 0.12); s.text(W / 2, y0 - 1, t, 8.5, bg=True)
        s.line(-1, 0, -5, 0, GREY, 0.08); s.line(-1, H, -5, H, GREY, 0.08)
        s.line(-4, 0, -4, H, INK, 0.12); s.text(-4, H / 2 - 1, fmt(H), 8.5, bg=True)
        for n, x, y, d, do, di, fit in holes:
            if n == "回り止め":
                s.text(x + 3, y - 18.5, "回り止め φ3", 7.5, align="l", bg=True)
                s.line(x + 0.6, y - 1.6, x + 5, y - 15.8, GREY, 0.1)
            elif y > 30:
                s.text(x, y + 9.3, n, 7.5, bg=True)
                s.text(x, y + 6.8, f"φ{fmt(d)}", 7.5, bg=True)
            else:
                r = max(d, do if n != "ボリューム" else 0) / 2
                s.text(x, y - r - 3.2, n, 7.5, RED if fit else INK, bg=True)
                s.text(x, y - r - 6, f"φ{fmt(d)}", 7.5, RED if fit else INK, bg=True)
    c.setFont("JP", 8.5); c.setFillColor(INK)
    for i, t in enumerate((
        "赤：基板を差す溝の高さで決まる。図面から読んだ溝（パネル下端から 11.05〜13.04）に基板を差したときの計算値。",
        "　　実物合わせであける。基板が別の溝に入るなら、この穴と DC ジャックの高さを見直す。",
        "スピーカー端子の内側のラグは真上に向けると天井に当たる（ラグの先まで 12.8mm、天井まで 9.6mm）。斜め下へ向ける。",
    )):
        c.drawString(20 * mm, (56 - 5.5 * i) * mm, t)
    c.showPage()


if __name__ == "__main__":
    check()
    pdfmetrics.registerFont(TTFont("JP", FONT))
    c = canvas.Canvas(str(PDF), pagesize=(210 * mm, 297 * mm), invariant=1)
    c.setTitle("アンプ パネル加工図")
    page_template(c); page_dims(c); c.save()
    for n, name in ((1, "panel-template"), (2, "panel-drawing")):
        subprocess.run(["pdftoppm", "-r", "150", "-f", str(n), "-l", str(n), "-singlefile", "-png",
                        str(PDF), str(ROOT / "docs" / name)], check=True)
