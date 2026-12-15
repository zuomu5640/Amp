# 基板の配置案の図（docs/pcb-layout.png）を描くスクリプト
# 使い方: python -I -X utf8 hardware/layout_plan.py docs/pcb-layout.png
# 座標は基板の上から見た mm。X = 左端（前から見て左）から右へ、Y = 前端から後ろへ。
# 図は後ろ（背面パネル側）が上になるように描く。KiCad では原点を左後ろの角に置くので、
# KiCad の座標は x = X、y = 115 − Y（docs/pcb-layout.md の表はこの KiCad 座標で書く）。
import sys
from PIL import Image, ImageDraw, ImageFont

W, L = 99.6, 115.0          # 基板の幅・奥行き
S, M = 7, 60                # 1mm あたりの画素数、余白
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
f = lambda n: ImageFont.truetype(FONT, n)

img = Image.new("RGB", (int(W * S + 2 * M + 260), int(L * S + 2 * M + 40)), "white")

d = ImageDraw.Draw(img)
def P(x, y): return (M + x * S, M + (L - y) * S)
def rect(x0, y0, x1, y1, fill=None, outline="black", width=2, dash=False):
    a, b = P(x0, y1), P(x1, y0)
    d.rectangle([a, b], fill=fill, outline=None if dash else outline, width=width)
    if dash:
        for (p, q) in ((a, (b[0], a[1])), ((b[0], a[1]), b), (b, (a[0], b[1])), ((a[0], b[1]), a)):
            n = int(max(abs(q[0] - p[0]), abs(q[1] - p[1])) / 8)
            for i in range(0, n, 2):
                t0, t1 = i / n, min((i + 1) / n, 1)
                d.line([(p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0),
                        (p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1)], fill=outline, width=width)
def text(x, y, t, size=13, color="black", anchor="la"):
    d.text(P(x, y), t, font=f(size), fill=color, anchor=anchor)

# 立入禁止・高さ制限の帯
rect(0, 0, 5, L, fill="#e6e6e6", outline=None)
rect(W - 5, 0, W, L, fill="#e6e6e6", outline=None)
rect(5, 0, W - 5, 20, fill="#fff3c4", outline=None)
rect(81, 100, W - 5, L, fill="#fde0dc", outline=None)

# ブロック（色は役割ごと）
AN, PW, AMP, OUT, POP = "#d7ecff", "#ffe2bf", "#d9f2d0", "#efd9f7", "#fff8d6"
blocks = [
    (5, 96, 18, L, AN, "J4\n4.4mm"),
    (5, 80, 31, 95, AN, "A 入力\nR1–R4\nC1–C4"),
    (5, 60, 31, 79, AN, "B 差動受け\nU1, R10–R17"),
    (5, 52, 31, 59, AN, "C5, C6"),
    (5, 32, 31, 51, AN, "C 電源 RC・VREF\nR20, C10, C11\nR21, R22, C12"),
    (5, 21, 14, 29, AN, "J3\nR30"),
    (15, 21, 31, 29, AN, "J5（5P）"),
    (33, 46, 38, 70, AMP, "C30\n–\nC35\nR31\nR32\nR26\nC24"),
    (39, 41, 51, 50, AMP, "C36（220μF）\nC38, C40\nC42, C43"),
    (39, 51, 51, 64, AMP, "U2\nTPA3128D2\n1 番：左後ろ"),
    (52, 41, 57, 74, AMP, "C44\n–\nC47\n\nC50\n–\nC53\n\nR40\n–\nR43"),
    (39, 65, 51, 74, AMP, "C37（220μF）\nC39, C41\n31・32 番側"),
    (58, 28, 73, 87, OUT, "L3\n（PR・29 番）\n\n\nL4\n（NR・27 番）\n\n\nL1\n（PL・23 番）\n\n\nL2\n（NL・21 番）"),
    (74, 28, 83, 87, OUT, "C54\n–\nC57\n\nC58\n–\nC61\n\nR44\n–\nR47"),
    (40, 89, 54, 97, OUT, "J7 SPK_R"),
    (69, 89, 83, 97, OUT, "J6 SPK_L"),
    (84, 91, W - 5, 98, PW, "J1"),
    (84, 63, W - 5, 90, PW, "F1\nヒュー\nズ\nホルダー"),
    (84, 57, W - 5, 62, PW, "D1"),
    (84, 48, W - 5, 56, PW, "J2"),
    (40, 3, 84, 19, POP, ""),
]
for x0, y0, x1, y1, c, t in blocks:
    rect(x0, y0, x1, y1, fill=c, outline="#555555", width=2)
    text((x0 + x1) / 2, (y0 + y1) / 2 + 0.0, t, 12, anchor="mm")

text(62, 17.2, "H ポップ音対策（表面実装のみ）", 12, anchor="mm")
text(62, 15.0, "U3 78L05, U4 TPS3808, R23–R25, C20–C23", 11, anchor="mm")
# KiCad 座標の目盛り（左端に y、下端に x。10mm ごと）
for k in range(0, 116, 10):
    text(-1, L - k, str(k), 10, "#666666", "rm")
for k in range(0, 100, 10):
    text(k, -1.2, str(k), 10, "#666666", "mt")
text(-1, L + 3.2, "KiCad y", 10, "#666666", "rm")
# 基板の外形
rect(0, 0, W, L, outline="black", width=3)

# パネル部品の位置（上に重なるもの。破線）
for cx, r, t in ((50, 8, "ボリューム本体"), (82, 4, "スイッチ"), (20, 3, "LED")):
    rect(cx - r, 0.5, cx + r, 12.5 if t != "LED" else 8, outline="#b03030", width=2, dash=True)
    text(cx, 6, t, 11, "#b03030", "mm")
for cx in (36, 55, 68, 87):
    rect(cx - 5.6, 100, cx + 5.6, L, outline="#7030a0", width=2, dash=True)
text(61.5, L + 1.8, "↓ スピーカー端子 4 個（上段。基板より上を通る）", 11, "#7030a0", "mm")
rect(83, 101, 93, L, outline="#b03030", width=2, dash=True)
text(88, 103, "DCジャック", 10, "#b03030", "mm")

# 寸法と向き
text(W / 2, L + 5.2, "背面パネル（後ろ）", 16, anchor="mm")
text(W / 2, -5.5, "前面パネル（前）", 16, anchor="mm")
text(W / 2, -8.2, f"幅 {W}mm", 13, anchor="mm")
d.text((M + W * S + 12, M + L * S / 2), f"奥行き\n{L}mm", font=f(13), fill="black", anchor="lm")

# 凡例
lx, ly = M + W * S + 70, M + 10
legend = [("#e6e6e6", "左右 5mm：部品を置かない（ケースの溝）"), ("#fff3c4", "前 20mm：高さ 4mm 以下だけ"),
          ("#fde0dc", "DC ジャックの下：背の高い部品なし"), (AN, "アナログ（差動受け・VREF）"),
          (AMP, "パワーアンプ IC まわり"), (OUT, "出力フィルタ・スピーカー"), (PW, "電源入力"), (POP, "ポップ音対策")]
for i, (c, t) in enumerate(legend):
    y = ly + i * 44
    d.rectangle([lx, y, lx + 22, y + 22], fill=c, outline="#555555")
    d.multiline_text((lx + 30, y + 2), t.replace("：", "：\n"), font=f(12), fill="black")
d.text((lx, ly + len(legend) * 44 + 10), "破線：パネル部品\n（基板の上に来る）\n\n上から見た図\n左右は前から見た向き", font=f(12), fill="#333333")
img.save(sys.argv[1])
print("saved", sys.argv[1], img.size)
