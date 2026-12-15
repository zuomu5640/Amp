# 回路図（hardware/amp.kicad_sch）を生成するスクリプト
# 使い方: python gen_sch.py   （hardware/ で実行）
# 接続は docs/circuit.md と TI EVM（SLOU457 Figure 4）に従う。
# 信号の流れに沿って左から右へ部品を並べ、基本は線で直接つなぐ。線が長く回り込む所だけラベル（VREF・SDZ・VOL_L・VOL_R）。
# 座標の単位は 2.54mm（1 マス）。接続の正しさは check_netlist.py で intended_nets.json と照合する。
import io, re, uuid, os, json, math

KI = os.environ.get("KICAD_SHARE", "C:/Program Files/KiCad/10.0/share/kicad")  # クラウドでは Docker イメージの /usr/share/kicad
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "lib", "amp.kicad_sym")
NS = uuid.UUID("6f1c3b52-6a39-4b0e-9a55-2f7f6c0a1d01")
def uid(*k): return str(uuid.uuid5(NS, "/".join(map(str, k))))
ROOT = uid("root")
def q(s): return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'

# ------------------------------------------------------------ ライブラリ読み込み
def blocks(path):
    s = open(path, encoding="utf-8").read()
    out = {}
    for m in re.finditer(r'\n\t\(symbol "([^"]+)"\n', s):
        i = m.start() + 1
        j = s.find('\n\t(symbol "', i + 5)
        if j < 0: j = s.rfind('\n)')
        out[m.group(1)] = s[i:j].rstrip() + "\n"
    return out

amp = blocks(LIB)
stock = {"power": blocks(f"{KI}/symbols/power.kicad_sym"),
         "Connector_Generic": blocks(f"{KI}/symbols/Connector_Generic.kicad_sym")}

def props_of(b):
    return re.findall(r'\t\t\(property "([^"]+)" "((?:[^"\\]|\\.)*)"\n(.*?)\n\t\t\)\n', b, re.S)

def flatten(libname, name):
    """派生シンボルを展開して、回路図に埋め込む形（lib_id 付き）にする"""
    src = amp if libname == "amp" else stock[libname]
    b = src[name]
    m = re.search(r'\(extends "([^"]+)"\)', b)
    if m:
        base = src[m.group(1)]
        dprops = props_of(b)
        # base のヘッダ（プロパティより前）と、サブシンボル以降
        head = base[:base.find('\t\t(property')]
        tail = base[base.find('\t\t(symbol "'):]
        bprops = {k: (v, r) for k, v, r in props_of(base)}
        names = [k for k, _, _ in dprops]
        ptxt = ""
        for k, v, r in dprops:
            ptxt += f'\t\t(property "{k}" "{v}"\n{r}\n\t\t)\n'
        for k, (v, r) in bprops.items():
            if k not in names:
                ptxt += f'\t\t(property "{k}" "{v}"\n{r}\n\t\t)\n'
        bn = m.group(1)
        tail = tail.replace(f'(symbol "{bn}_', f'(symbol "{name}_')
        b = head.replace(f'(symbol "{bn}"', f'(symbol "{name}"') + ptxt + tail
    b = b.replace(f'\t(symbol "{name}"\n', f'\t(symbol "{libname}:{name}"\n', 1)
    # 1 段深くインデント（lib_symbols の中に入れるため）
    return "".join("\t" + l if l.strip() else l for l in b.splitlines(True))

def pins_of(flat):
    """ピン: {(unit): [(number, name, x, y, angle, type)]}  unit 0 = 全ユニット共通"""
    res = {}
    # サブシンボルを順に切り出す
    for m in re.finditer(r'\n\t\t\t\(symbol "([^"]+)_(\d+)_(\d+)"\n', flat):
        unit = int(m.group(2))
        i = m.end(); j = flat.find('\n\t\t\t(symbol "', i)
        if j < 0: j = len(flat)
        sub = flat[i:j]
        for p in re.finditer(r'\(pin (\w+) \w+\n\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\).*?\(name "((?:[^"\\]|\\.)*)".*?\(number "([^"]+)"', sub, re.S):
            res.setdefault(unit, []).append((p.group(6), p.group(5), float(p.group(2)), float(p.group(3)), int(p.group(4)), p.group(1)))
    return res

def field(flat, k):
    m = re.search(r'\(property "%s" "((?:[^"\\]|\\.)*)"' % re.escape(k), flat)
    return m.group(1) if m else ""

# ------------------------------------------------------------ 描画の部品
used_libs = {}
items = []
placed_refs = []
pin_pts = []        # ピン端・電源記号の位置（mm）
wires = []          # ((x0,y0),(x1,y1)) mm
cnt = {"pwr": 0, "flg": 0, "w": 0, "nc": 0, "lbl": 0, "txt": 0}
U = 2.54
def mm(v): return round(v * U, 2)

def rot(px, py, a):
    r = math.radians(a)
    return (round(px * math.cos(r) - py * math.sin(r), 4), round(px * math.sin(r) + py * math.cos(r), 4))

def prop_txt(k, v, x, y, a=0, hide=True, justify=None):
    h = "\n\t\t\t(hide yes)" if hide else ""
    j = f"\n\t\t\t\t(justify {justify})" if justify else ""
    return f'\t\t(property {q(k)} {q(v)}\n\t\t\t(at {x} {y} {a}){h}\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t){j}\n\t\t\t)\n\t\t)\n'

FP_OVERRIDE = {}
VALUE_OVERRIDE = {}

def put(ref, lib_id, x, y, a=0, unit=1, mirror=False, vis=None, in_bom=True):
    """部品を (x, y)（マス）に置く。戻り値: {ピン番号: (x, y)}（マス）。
    vis: {"Reference"/"Value": (dx, dy[, 寄せ])}（マス、部品中心から）"""
    libname, name = lib_id.split(":")
    if lib_id not in used_libs: used_libs[lib_id] = flatten(libname, name)
    flat = used_libs[lib_id]
    allp = pins_of(flat)
    pins = allp.get(0, []) + allp.get(unit, [])
    X, Y = mm(x), mm(y)
    out = {}
    for num, pname, px, py, pa, ptype in pins:
        if mirror:
            assert a == 0
            dx, dy = -px, py
        else:
            dx, dy = rot(px, py, a)
        pt = (round(X + dx, 2), round(Y - dy, 2))
        pin_pts.append(pt)
        out[num] = (round(pt[0] / U, 3), round(pt[1] / U, 3))
    key = (ref, unit)
    s = (f'\t(symbol\n\t\t(lib_id {q(lib_id)})\n\t\t(at {X} {Y} {a})\n' + ('\t\t(mirror y)\n' if mirror else '') +
         f'\t\t(unit {unit})\n\t\t(exclude_from_sim no)\n'
         f'\t\t(in_bom {"yes" if in_bom else "no"})\n\t\t(on_board {"yes" if in_bom else "no"})\n\t\t(dnp no)\n\t\t(uuid "{uid("sym", key)}")\n')
    vis = vis or {}
    for k in ["Reference", "Value", "Footprint", "Datasheet", "Description", "LCSC", "MPN", "Manufacturer"]:
        v = ref if k == "Reference" else field(flat, k)
        if k == "Value" and ref in VALUE_OVERRIDE: v = VALUE_OVERRIDE[ref]
        if k == "Footprint" and ref in FP_OVERRIDE: v = FP_OVERRIDE[ref]
        if k in ("LCSC", "MPN", "Manufacturer") and not re.search(r'\(property "%s"' % k, flat):
            continue
        if k in vis:
            t = vis[k]
            # 回転した部品でも文字は横書きにする。回転・反転時は寄せが入れ替わるので中央寄せだけ使う
            just = t[2] if len(t) > 2 and a == 0 and not mirror else None
            s += prop_txt(k, v, round(X + t[0] * U, 2), round(Y + t[1] * U, 2), 90 if a in (90, 270) else 0, hide=False, justify=just)
        else:
            s += prop_txt(k, v, X, Y)
    for pnum in [p_[0] for p_ in pins]:
        s += f'\t\t(pin {q(pnum)}\n\t\t\t(uuid "{uid("pin", key, pnum)}")\n\t\t)\n'
    s += (f'\t\t(instances\n\t\t\t(project "amp"\n\t\t\t\t(path "/{ROOT}"\n\t\t\t\t\t(reference {q(ref)})\n\t\t\t\t\t(unit {unit})\n'
          f'\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n')
    items.append(s)
    if not ref.startswith("#"): placed_refs.append((ref, lib_id, unit))
    return out

def W(*pts):
    """折れ線（マス）。各区間は水平か垂直"""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        a, b = (mm(x0), mm(y0)), (mm(x1), mm(y1))
        assert a != b and (a[0] == b[0] or a[1] == b[1]), ("斜めの線", pts)
        cnt["w"] += 1
        wires.append((a, b))
        items.append(f'\t(wire\n\t\t(pts\n\t\t\t(xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "{uid("w", cnt["w"])}")\n\t)\n')

def PWR(net, pt, d=None):
    """電源記号。d: 記号が向く方向（省略時は GND=下、それ以外=上）"""
    x, y = pt
    if d is None: d = "D" if net == "GND" else "U"
    a = ({"D": 0, "R": 90, "U": 180, "L": 270} if net == "GND" else {"U": 0, "L": 90, "D": 180, "R": 270})[d]
    off = {"D": (0, 1.6), "U": (0, -1.6), "L": (-2.2, 0), "R": (2.2, 0)}[d]
    cnt["pwr"] += 1
    put(f"#PWR{cnt['pwr']:03d}", f"power:{net}", x, y, a, vis={"Value": off})

def FLAG(pt):
    cnt["flg"] += 1
    put(f"#FLG{cnt['flg']:02d}", "power:PWR_FLAG", pt[0], pt[1], 0)

def NC(pt):
    cnt["nc"] += 1
    items.append(f'\t(no_connect\n\t\t(at {mm(pt[0])} {mm(pt[1])})\n\t\t(uuid "{uid("nc", cnt["nc"])}")\n\t)\n')

def LBL(net, pt, d="R"):
    a, j = {"R": (0, "left bottom"), "L": (180, "right bottom")}[d]
    cnt["lbl"] += 1
    pin_pts.append((mm(pt[0]), mm(pt[1])))
    items.append(f'\t(label {q(net)}\n\t\t(at {mm(pt[0])} {mm(pt[1])} {a})\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify {j})\n\t\t)\n\t\t(uuid "{uid("lbl", cnt["lbl"])}")\n\t)\n')

def TXT(t, x, y, size=1.27, bold=False):
    cnt["txt"] += 1
    b = "\n\t\t\t\t(bold yes)" if bold else ""
    items.append(f'\t(text {q(t)}\n\t\t(exclude_from_sim no)\n\t\t(at {mm(x)} {mm(y)} 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size} {size}){b}\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n\t\t(uuid "{uid("txt", cnt["txt"])}")\n\t)\n')

def TITLE(t, x, y): TXT(t, x, y, 2.0, True)

def two(ref, lid, x, y, p1="T", vis=None):
    """2 端子部品。p1: 1 番ピンの向き T=上 B=下 L=左 R=右。(x, y) は部品の中心。戻り値 (1 番ピン, 2 番ピン)"""
    a = {"T": 0, "B": 180, "L": 90, "R": 270}[p1]
    cap = lid.split(":")[1].startswith("C")
    if vis is None:
        if p1 in "TB":
            vis = {"Reference": (1.1, -0.5, "left"), "Value": (1.1, 0.5, "left")} if p1 == "T" else {"Reference": (2.6, -0.5), "Value": (2.6, 0.5)}
        else:
            o = 1.4 if cap else 1.0
            vis = {"Reference": (0, -o), "Value": (0, o)}
    p = put(ref, lid, x, y, a, vis=vis)
    return p["1"], p["2"]

# ================================================================ 部品の値・フットプリントの上書き（コネクタ）
WIRE_FP = "Connector_Wire:SolderWire-0.75sqmm_1x02_P4.8mm_D1.25mm_OD2.3mm"
FP_OVERRIDE.update({"J1": WIRE_FP, "J2": WIRE_FP, "J6": WIRE_FP, "J7": WIRE_FP,
                    "J3": "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
                    "J5": "Connector_JST:JST_XH_B5B-XH-A_1x05_P2.50mm_Vertical"})
VALUE_OVERRIDE.update({"J1": "DC_IN", "J2": "POWER_SW", "J3": "LED", "J5": "VOLUME", "J6": "SPK_L", "J7": "SPK_R"})
C2 = "Connector_Generic:Conn_01x02"

# ================================================================ 1. 電源入力
TITLE("1. 電源入力", 8, 8)
y = 14
j1 = put("J1", C2, 10, y, mirror=True, vis={"Reference": (-0.5, -2.2), "Value": (-0.5, -1.2)})
TXT("DC ジャック（パネル）へ（1 = ＋ 中心）", 6, y + 5.6)
f1a, f1b = two("F1", "amp:F_MF-563_T4A", 19, y, "L")
W(j1["1"], f1a)
W(j1["2"], (14, y + 1), (14, y + 2)); PWR("GND", (14, y + 2))
j2 = put("J2", C2, 32, y - 4, 90, vis={"Reference": (4.2, -0.6), "Value": (4.2, 0.6)})
TXT("電源スイッチ（パネル）へ", 29, y - 6.6)
W(f1b, (32, y), j2["1"])
d1 = put("D1", "amp:D_SS54", 26, y + 2.5, 270, vis={"Reference": (1.8, -0.5), "Value": (1.8, 0.5)})
W((26, y), d1["1"]); W(d1["2"], (26, y + 5)); PWR("GND", (26, y + 5))
W(d1["2"], (24, y + 4)); FLAG((24, y + 4))
TXT("逆接続のとき約 −0.5V に抑える", 29.5, y + 2.9)
r30a, r30b = two("R30", "amp:R_10k_1206", 49, y, "L")
W(j2["2"], (33, y), r30a)
W((39, y), (39, y - 1)); FLAG((39, y - 1))
W((43, y), (43, y - 1)); PWR("+24V", (43, y - 1))
j3 = put("J3", C2, 57, y, vis={"Reference": (1.2, 0, "left"), "Value": (1.2, 1.1, "left")})
W(r30b, j3["1"])
W(j3["2"], (54, y + 1), (54, y + 2)); PWR("GND", (54, y + 2))
TXT("電源 LED（パネル）へ（1 = アノード）", 49, y + 5.6)

# ================================================================ 2. 入力・差動受け・ボリューム
TITLE("2. バランス入力 → 差動受け（0.3 倍）→ ボリューム", 8, 23)
JX, JY = 11, 43
j4 = put("J4", "amp:Jack_4.4mm_NBA1-24-001", JX, JY, vis={"Reference": (-2, -4.7, "left"), "Value": (-2, 5.6, "left")})
TXT("4.4mm 5 極", JX - 2, JY + 6.8)
NC(j4["B"]); NC(j4["TC"])
W(j4["S"], (17, 44), (17, 45)); PWR("GND", (17, 45))
J5X, J5Y = 62, 42
j5 = put("J5", "Connector_Generic:Conn_01x05", J5X, J5Y, vis={"Reference": (1.2, -0.6, "left"), "Value": (1.2, 0.6, "left")})
TXT("ボリューム（パネル、2 連 10kΩ A）へ", J5X - 3.5, J5Y + 5.2)
TXT("1 = L 上端　2 = L ワイパー　3 = GND", J5X - 3.5, J5Y + 6.3)
TXT("4 = R 上端　5 = R ワイパー", J5X - 3.5, J5Y + 7.4)
TXT("ワイパー（VOL_L・VOL_R）は 5. の入力へ", J5X - 3.5, J5Y + 8.5)
W(j5["3"], (59, 42)); PWR("GND", (59, 42), "L")
ch = [dict(n="L", yT=28, jP="T", jN="R1", xP=19, xN=20, c=(1, 2, 5), r=(1, 2, 10, 11, 12, 13), u=1, op=("3", "2", "1"), jv="1"),
      dict(n="R", yT=50, jP="R2", jN="R3", xP=21, xN=19, c=(3, 4, 6), r=(3, 4, 14, 15, 16, 17), u=2, op=("5", "6", "7"), jv="4")]
for c in ch:
    yT = c["yT"]; yB = yT + 7; yc = yT + 3.5
    # ジャック → 2 本のレーン
    W(j4[c["jP"]], (c["xP"], j4[c["jP"]][1]), (c["xP"], yT), (23, yT))
    W(j4[c["jN"]], (c["xN"], j4[c["jN"]][1]), (c["xN"], yB), (23, yB))
    for k, yl in enumerate((yT, yB)):
        ra, rb = two(f"R{c['r'][k]}", "amp:R_100k_0603", 23, yl + 1.5, "T")      # DAC 側を GND に落とす
        PWR("GND", rb)
        ca, cb = two(f"C{c['c'][k]}", "amp:CP_22u_35V_SMD", 28, yl, "R")          # 直流カット。＋ はオペアンプ側（12V）
        W((23, yl), cb)
        qa, qb = two(f"R{c['r'][2 + 2 * k]}", "amp:R_10k_0.1%_0603", 34, yl, "L")
        W(ca, qa)
        W(qb, (40, yl))
    u = put("U1", "amp:NE5532DR", 44, yc, unit=c["u"], vis={"Reference": (1, -2, "left"), "Value": (1, 2, "left")})
    W((40, yT), (40, u[c["op"][0]][1]), u[c["op"][0]])
    W((40, yB), (40, u[c["op"][1]][1]), u[c["op"][1]])
    # ＋入力 → VREF（中点電圧）
    va, vb = two(f"R{c['r'][3]}", "amp:R_3k_0.1%_0603", 38, yT - 1.5, "B")
    W(vb, (40, yT - 3)); LBL("VREF", (40, yT - 3))
    # 帰還
    fa, fb = two(f"R{c['r'][5]}", "amp:R_3k_0.1%_0603", 43, yB + 3, "L")
    W((38, yB), (38, yB + 3), fa)
    out = u[c["op"][2]]
    W(fb, (49, yB + 3), (49, yc))
    oa, ob = two(f"C{c['c'][2]}", "amp:CP_22u_35V_SMD", 53, yc, "L")               # ＋ はオペアンプ側
    W(out, oa)
    jv = j5[c["jv"]]
    W(ob, (56, yc), (56, jv[1]), jv)
TXT("ゲイン = 3k / 10k = 0.3 倍（−10.5dB）", 36, 41.6)
# ワイパー → パワーアンプ入力。線だとコネクタを回り込んで長くなるので、ここはラベルでつなぐ
W(j5["2"], (58.5, 41)); LBL("VOL_L", (58.5, 41), "L")
W(j5["5"], (58.5, 44)); LBL("VOL_R", (58.5, 44), "L")

# ================================================================ 5. パワーアンプ
TITLE("5. パワーアンプ TPA3128D2（TI 評価基板 SLOU457 と同じ回路）", 62, 8)
CX, CY = 106, 42
u2 = put("U2", "amp:TPA3128D2DAP", CX, CY, vis={"Reference": (-5, -22.6, "left"), "Value": (2.7, -22.6, "left")})
PX, PR = CX - 7, CX + 7
# --- 電源とパスコン
RY = 12
W((61, RY), (CX, RY), (CX, 17))
W(u2["18"], (CX - 2, 17), (CX + 2, 17), u2["17"])
for n in ("19", "31", "32"): W(u2[n], (u2[n][0], 17))
PWR("+24V", (61, RY))
bank = [("C36", "amp:CP_220u_35V_THT"), ("C38", "amp:C_100n_0603"), ("C40", "amp:C_1n_0603"),
        ("C37", "amp:CP_220u_35V_THT"), ("C39", "amp:C_100n_0603"), ("C41", "amp:C_1n_0603"),
        ("C42", "amp:C_10u_1210"), ("C43", "amp:C_1u_0603")]
for (ref, lid), bx in zip(bank, (63, 69, 74, 79, 85, 90, 95, 100)):
    a, b = two(ref, lid, bx, RY + 1.5, "T")
    PWR("GND", b)
TXT("C36・C38・C40 は 18・19 番ピン、C37・C39・C41 は 31・32 番ピン、", 62, 19.2)
TXT("C42・C43 は 17 番ピン（AVCC）のすぐ近くに置く", 62, 20.3)
W(u2["9"], (CX - 2, 67), (CX + 2, 67), u2["33"])
for n in ("22", "25", "28"): W(u2[n], (u2[n][0], 67))
PWR("GND", (CX, 67))
# --- 制御
W(u2["2"], (PX - 5, u2["2"][1])); LBL("SDZ", (PX - 5, u2["2"][1]), "L")
W(u2["3"], (PX - 5, u2["3"][1])); LBL("SDZ_DRV", (PX - 5, u2["3"][1]), "L")
TXT("4. の遅延回路から", PX - 12, 22.9)
# --- 入力（ボリュームのワイパーから）
c30a, c30b = two("C30", "amp:C_1u_0805", PX - 6, 28, "L"); W(c30b, u2["10"])
W(c30a, (PX - 10, 28)); LBL("VOL_L", (PX - 10, 28), "L")
c32a, c32b = two("C32", "amp:C_1u_0805", PX - 6, 36, "L"); W(c32b, u2["4"])
W(c32a, (PX - 10, 36)); LBL("VOL_R", (PX - 10, 36), "L")
for ref, pn, yy in (("C31", "11", 32), ("C33", "5", 40)):
    a, b = two(ref, "amp:C_1u_0805", PX - 6, yy, "R"); W(a, u2[pn])
    W(b, (PX - 9, yy), (PX - 9, yy + 1)); PWR("GND", (PX - 9, yy + 1))
TXT("C31・C33 はボリュームの GND の", PX - 24, 31.4)
TXT("近くで GND につなぐ", PX - 24, 32.5)
TXT("ボリュームのワイパーから", PX - 24, 27.6)
# --- ゲイン・GVDD・SYNC
a, b = two("R31", "amp:R_5k6_0603", PX - 5, 44, "R"); W(a, u2["8"])
W(b, (PX - 8, 44), (PX - 8, 45)); PWR("GND", (PX - 8, 45))
TXT("20dB・マスター", PX - 14.5, 43.6)
a, b = two("C34", "amp:C_1u_0805", PX - 5, 48, "R")
W(a, u2["6"]); W(u2["7"], (PX - 2, 49), (PX - 2, 48))
W(b, (PX - 8, 48), (PX - 8, 49)); PWR("GND", (PX - 8, 49))
TXT("出力制限なし", PX - 14.5, 47.6)
a, b = two("R32", "amp:R_4k7_0603", PX - 5, 53, "R"); W(a, u2["16"])
ca, cb = two("C35", "amp:C_47p_0603", PX - 8, 54.5, "T", vis={"Reference": (-2.6, -0.5), "Value": (-2.6, 0.5)})
W(b, ca); PWR("GND", cb)
# --- GND に落とす設定ピン
for n in ("12", "1", "15", "14"): W(u2[n], (PX - 2, u2[n][1]))
W(u2["13"], (PX - 2, 61), (PX - 2, 57)); W((PX - 2, 61), (PX - 2, 62)); PWR("GND", (PX - 2, 62))
TXT("ミュートなし・低アイドル損失・", PX - 13.5, 58.7)
TXT("400kHz（AM2〜0 = 000）", PX - 13.5, 59.8)
# --- 出力 4 系統：ブートストラップ → スナバ → LC フィルタ → ゾーベル → スピーカー
outs = [("24", "23", "PL"), ("20", "21", "NL"), ("30", "29", "PR"), ("26", "27", "NR")]
spk = {}
for k, (bs, op, sfx) in enumerate(outs):
    o = u2[op][1]
    a, b = two(f"C{44 + k}", "amp:C_220n_0603", PR + 3, o - 1.5, "T"); W(u2[bs], a)
    a, b = two(f"C{50 + k}", "amp:C_330p_0603", PR + 8, o + 1.5, "T")
    a, b = two(f"R{40 + k}", "amp:R_10R_0805", PR + 8, o + 4.5, "T"); PWR("GND", b)
    la, lb = two(f"L{1 + k}", "amp:L_10u_SRP1265A", PR + 15, o, "L", vis={"Reference": (0, -1.3), "Value": (0, 1.1)})
    W(u2[op], la)
    a, b = two(f"C{54 + k}", "amp:C_680n_1206", PR + 20, o + 1.5, "T"); PWR("GND", b)
    a, b = two(f"C{58 + k}", "amp:C_10n_0603", PR + 25, o + 1.5, "T")
    a, b = two(f"R{44 + k}", "amp:R_3R3_0603", PR + 25, o + 4.5, "T"); PWR("GND", b)
    spk[sfx] = (lb, o)
TXT("ブートストラップ", PR + 1.2, 22.6); TXT("スナバ", PR + 7, 26.8); TXT("LC フィルタ（遮断 約 61kHz）", PR + 13, 25.6); TXT("ゾーベル", PR + 24, 26.8)
for ref, val, sy, (p, n) in (("J6", "L", 33, ("PL", "NL")), ("J7", "R", 53, ("PR", "NR"))):
    j = put(ref, C2, PR + 34, sy, vis={"Reference": (1.2, 0, "left"), "Value": (1.2, 1.1, "left")})
    W(spk[p][0], (PR + 31, spk[p][1]), (PR + 31, sy), j["1"])
    W(spk[n][0], (PR + 29, spk[n][1]), (PR + 29, sy + 1), j["2"])
    TXT(f"スピーカー {val}（1 = ＋、2 = −）", PR + 32.5, sy + 3.4)
TXT("BTL 出力：スピーカーの − は GND ではない", PR + 31, 63.5)

# ================================================================ 3. オペアンプ電源と中点電圧
TITLE("3. オペアンプ電源（100Ω＋220µF）と中点電圧 VREF", 8, 67)
y = 71
a, b = two("R20", "amp:R_100R_2512", 14, y, "L")
W((10, y), a); PWR("+24V", (10, y))
W(b, (39, y))
W((17, y), (17, y - 1)); FLAG((17, y - 1))
a, b = two("C10", "amp:CP_220u_35V_THT", 21, y + 1.5, "T"); PWR("GND", b)
a, b = two("C11", "amp:C_100n_0603", 27, y + 1.5, "T"); PWR("GND", b)
u1c = put("U1", "amp:NE5532DR", 33, y + 4, unit=3, vis={"Reference": (0.6, -0.5, "left"), "Value": (0.6, 0.6, "left")})
W(u1c["8"], (u1c["8"][0], y)); PWR("GND", u1c["4"])
a, b = two("R21", "amp:R_10k_0603", 39, y + 1.5, "T")
a2, b2 = two("R22", "amp:R_10k_0603", 39, y + 4.5, "T"); PWR("GND", b2)
ca, cb = two("C12", "amp:CP_22u_35V_SMD", 44, y + 4.5, "T"); PWR("GND", cb)
W(b, ca, (50, y + 3)); LBL("VREF", (50, y + 3))
TXT("約 11.5V（オペアンプ電源の半分）", 46, y + 1.5)
TXT("遮断 約 7Hz。D 級のスイッチングノイズを除く", 19, y - 0.7)

# ================================================================ 4. ポップ音対策
TITLE("4. ポップ音対策：電源が約 21V を超えて約 1.9 秒後にアンプを起動", 8, 83)
y = 89
W((10, y), (17, y)); PWR("+24V", (10, y))
a, b = two("C20", "amp:C_1u_0603", 13, y + 1.5, "T"); PWR("GND", b)
u3 = put("U3", "amp:78L05_SOT89", 20, y, vis={"Reference": (0, -2.6), "Value": (0, -1.6)})
assert u3["3"] == (17, y), u3
PWR("GND", u3["2"])
W(u3["1"], (30, y), (30, y - 1)); PWR("+5V", (30, y - 1))
a, b = two("C21", "amp:C_1u_0603", 26, y + 1.5, "T"); PWR("GND", b)
# 電圧監視 IC
UX, UY = 54.5, 95
u4 = put("U4", "amp:TPS3808G01DRV", UX, UY, vis={"Reference": (-2.5, -4.6, "left"), "Value": (1.6, 4.6, "left")})
vy = u4["1"][1]
W(u4["1"], (48, vy), (48, vy - 5.5)); PWR("+5V", (48, vy - 5.5))
a, b = two("C22", "amp:C_100n_0603", 52.5, vy - 4.5, "L")
W((48, vy - 4.5), a); W(b, (58.5, vy - 4.5), (58.5, vy - 3.5)); PWR("GND", (58.5, vy - 3.5))
a, b = two("R23", "amp:R_510k_0603", 42, vy - 0.5, "T"); PWR("+24V", a)
a2, b2 = two("R24", "amp:R_10k_0603", 42, vy + 2.5, "T"); PWR("GND", b2)
W(b, u4["2"])
TXT("しきい値 0.405V × (510k+10k)/10k = 21.1V", 28, vy + 8.4)
ca, cb = two("C23", "amp:C_330n_25V_0603", 46, vy + 3.5, "T", vis={"Reference": (1.1, 0.3, "left"), "Value": (1.1, 1.3, "left")}); PWR("GND", cb)
W(u4["3"], ca)
NC(u4["4"])
W(u4["5"], (u4["5"][0], vy + 9), (u4["7"][0], vy + 9), u4["7"]); PWR("GND", (UX, vy + 9))
a, b = two("R25", "amp:R_22k_0603", 62, vy - 1.5, "T"); PWR("+5V", a)
# RESET・FAULTZ・引き上げ（SDZ_DRV）と、SDZ・C24 の間を R26 で分ける。C24 の放電電流が RESET（定格 5mA）に直接流れないように
ra, rb = two("R26", "amp:R_10k_0603", 66.5, vy, "L")
W(u4["6"], ra)
W((64, vy), (64, vy + 2)); LBL("SDZ_DRV", (64, vy + 2), "L")
W(rb, (73, vy)); LBL("SDZ", (73, vy))
a, b = two("C24", "amp:C_100n_0603", 71, vy + 1.5, "T"); PWR("GND", b)   # SDZ の変化を緩める（R26 と 1ms）。検算は sim/sdz_slew.cir
TXT("SDZ は 5. の SDZ へ、SDZ_DRV は 5. の FAULTZ へ", 62, vy + 5.8)
TXT("SDZ の変化 最大 約 3.3V/ms（定格 10V/ms）", 62, vy + 6.9)
TXT("RESET の電流 最大 約 0.5mA（定格 5mA）", 62, vy + 8.0)
TXT("遅延 330nF で約 1.9 秒", 28, vy + 9.6)
TXT("（電源を切るときのポップを小さくするため高め。17.8V だと約 4 倍）", 28, vy + 10.8)

# ------------------------------------------------------------ 接続点（ジャンクション）を自動で打つ
def on_seg(p, a, b):
    if a[0] == b[0] == p[0]: return min(a[1], b[1]) < p[1] < max(a[1], b[1])
    if a[1] == b[1] == p[1]: return min(a[0], b[0]) < p[0] < max(a[0], b[0])
    return False
ends = {}
for a, b in wires:
    for p in (a, b): ends[p] = ends.get(p, 0) + 1
for p in pin_pts: ends[p] = ends.get(p, 0) + 1
nj = 0
for p, n in sorted(ends.items()):
    if n >= 3 or any(on_seg(p, a, b) for a, b in wires):
        nj += 1
        items.append(f'\t(junction\n\t\t(at {p[0]} {p[1]})\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n\t\t(uuid "{uid("j", p)}")\n\t)\n')

libsyms = "\t(lib_symbols\n" + "".join(used_libs[k] for k in sorted(used_libs)) + "\t)\n"
sch = (f'(kicad_sch\n\t(version 20250610)\n\t(generator "amp_gen_sch")\n\t(generator_version "10.0")\n\t(uuid "{ROOT}")\n\t(paper "A3")\n'
       f'\t(title_block\n\t\t(title "NS-B210 用 D級アンプ（TPA3128D2）")\n\t\t(date "2026-12-15")\n\t\t(rev "0.3")\n'
       f'\t\t(comment 1 "回路: docs/circuit.md / 部品: docs/bom.md / gen_sch.py で生成")\n\t)\n'
       + libsyms + "".join(items) +
       f'\t(sheet_instances\n\t\t(path "/"\n\t\t\t(page "1")\n\t\t)\n\t)\n\t(embedded_fonts no)\n)\n')
io.open(os.path.join(HERE, "amp.kicad_sch"), "w", encoding="utf-8", newline="\n").write(sch)
print("symbols", len(placed_refs), "wires", len(wires), "junctions", nj, "labels", cnt["lbl"])
