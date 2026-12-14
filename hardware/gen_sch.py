# 回路図（hardware/amp.kicad_sch）を生成するスクリプト
# 使い方: python gen_sch.py   （hardware/ で実行）
# 接続は docs/circuit.md と TI EVM（SLOU457 Figure 4）に従う。
# 各ピンから短い線を出し、ネット名のラベル（GND・+24V・+5V は電源シンボル）でつなぐ方式。
import io, re, uuid, os, json

KI = "C:/Program Files/KiCad/10.0/share/kicad"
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

# ------------------------------------------------------------ 回路図の部品
used_libs = {}
items = []          # 出力するテキスト片
netlist = {}        # (ref, pin) -> net   検証用
placed_refs = []
pwr_count = [0]

import math
def rot(px, py, a):
    r = math.radians(a)
    return (round(px * math.cos(r) - py * math.sin(r), 4), round(px * math.sin(r) + py * math.cos(r), 4))

def g(v): return round(round(v / 1.27) * 1.27, 2)

POWER = {"GND": "GND", "+24V": "+24V", "+5V": "+5V"}

def label(net, x, y, d, key):
    """(x,y) にネット net を付ける。d は外向きの方向 (dx,dy)（画面座標）"""
    if net in POWER:
        # 電源シンボル。GND は図形が下向き、+V は上向きが基本
        if net == "GND":
            a = {(0, 1): 0, (1, 0): 90, (0, -1): 180, (-1, 0): 270}[d]
        else:
            a = {(0, -1): 0, (-1, 0): 90, (0, 1): 180, (1, 0): 270}[d]
        pwr_count[0] += 1
        place_power(POWER[net], x, y, a, f"#PWR{pwr_count[0]:03d}", key)
        return
    a, j = {(1, 0): (0, "left bottom"), (-1, 0): (180, "right bottom"), (0, -1): (90, "left bottom"), (0, 1): (270, "right bottom")}[d]
    items.append(f'\t(label {q(net)}\n\t\t(at {x} {y} {a})\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify {j})\n\t\t)\n\t\t(uuid "{uid("lbl", key)}")\n\t)\n')

def wire(x0, y0, x1, y1, key):
    items.append(f'\t(wire\n\t\t(pts\n\t\t\t(xy {x0} {y0}) (xy {x1} {y1})\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "{uid("w", key)}")\n\t)\n')

def nc(x, y, key):
    items.append(f'\t(no_connect\n\t\t(at {x} {y})\n\t\t(uuid "{uid("nc", key)}")\n\t)\n')

def prop_txt(k, v, x, y, a=0, hide=True):
    h = "\n\t\t\t(hide yes)" if hide else ""
    return f'\t\t(property {q(k)} {q(v)}\n\t\t\t(at {x} {y} {a}){h}\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n'

def symbol_inst(lib_id, x, y, a, unit, ref, flat, pins, key, vis=None, in_bom=True, rotation=0):
    vis = vis or {}
    s = (f'\t(symbol\n\t\t(lib_id {q(lib_id)})\n\t\t(at {x} {y} {a})\n\t\t(unit {unit})\n\t\t(exclude_from_sim no)\n'
         f'\t\t(in_bom {"yes" if in_bom else "no"})\n\t\t(on_board {"yes" if in_bom else "no"})\n\t\t(dnp no)\n\t\t(uuid "{uid("sym", key)}")\n')
    for k in ["Reference", "Value", "Footprint", "Datasheet", "Description", "LCSC", "MPN", "Manufacturer"]:
        v = ref if k == "Reference" else field(flat, k)
        if k in ("LCSC", "MPN", "Manufacturer") and not re.search(r'\(property "%s"' % k, flat):
            continue
        if k in vis:
            px, py = vis[k]; s += prop_txt(k, v, round(x + px, 2), round(y + py, 2), 90 if rotation in (90, 270) else 0, hide=False)
        else:
            s += prop_txt(k, v, x, y)
    for p in pins:
        s += f'\t\t(pin {q(p)}\n\t\t\t(uuid "{uid("pin", key, p)}")\n\t\t)\n'
    s += (f'\t\t(instances\n\t\t\t(project "amp"\n\t\t\t\t(path "/{ROOT}"\n\t\t\t\t\t(reference {q(ref)})\n\t\t\t\t\t(unit {unit})\n'
          f'\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n')
    items.append(s)

def place_power(name, x, y, a, ref, key):
    lid = f"power:{name}"
    if lid not in used_libs: used_libs[lid] = flatten("power", name)
    flat = used_libs[lid]
    vis = {"Value": {0: (0, 3.81), 90: (3.81, 0), 180: (0, -3.81), 270: (-3.81, 0)}[a] if name == "GND" else
           {0: (0, -3.81), 90: (-3.81, 0), 180: (0, 3.81), 270: (3.81, 0)}[a]}
    symbol_inst(lid, x, y, a, 1, ref, flat, ["1"], ("pwr", key), vis={"Value": vis["Value"]})

DIRECT = {}   # ("W", 名前) で指定したピン端 → 後でまとめて線でつなぐ

def junction(x, y, key):
    items.append(f'\t(junction\n\t\t(at {x} {y})\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n\t\t(uuid "{uid("j", key)}")\n\t)\n')

def place(ref, lib_id, x, y, a=0, nets=None, unit=1, stub=2.54, vis=None):
    """部品を置き、各ピンに短い線とネットを付ける。
    nets: {ピン番号: ネット名 / None（未接続）/ ("W", 名前)（同じ名前のピン同士を線で直結）}"""
    libname, name = lib_id.split(":")
    if lib_id not in used_libs: used_libs[lib_id] = flatten(libname, name)
    flat = used_libs[lib_id]
    allp = pins_of(flat)
    pins = allp.get(0, []) + allp.get(unit, [])
    x, y = g(x), g(y)
    ends = []   # (num, net, X, Y, d)
    allpins = []
    for num, pname, px, py, pa, ptype in pins:
        dx, dy = rot(px, py, a)
        X, Y = round(x + dx, 2), round(y - dy, 2)
        ox, oy = rot(math.cos(math.radians(pa)), math.sin(math.radians(pa)), a)
        d = (-int(round(ox)), int(round(oy)))   # 外向き（画面座標、y 下向き）
        allpins.append((X, Y, d))
        net = (nets or {}).get(num, "__missing__")
        assert net != "__missing__", (ref, num, pname)
        key = (ref, unit, num)
        if net is None:
            nc(X, Y, key); netlist[(ref, num)] = None; continue
        if isinstance(net, tuple):
            DIRECT.setdefault(net[1], []).append((X, Y, key, len(net) > 2)); netlist[(ref, num)] = net[1]; continue
        netlist[(ref, num)] = net
        ends.append((num, net, X, Y, d))
    occupied = {(round(X, 2), round(Y, 2)) for _, _, X, Y, _ in ends}
    done = set()
    for num, net, X, Y, d in ends:
        if num in done: continue
        key = (ref, unit, num)
        if net not in POWER:
            X2, Y2 = round(X + d[0] * stub, 2), round(Y + d[1] * stub, 2)
            wire(X, Y, X2, Y2, key); label(net, X2, Y2, d, key); done.add(num); continue
        # 同じ側で隣り合う、同じ電源ネットのピンをまとめる
        step = (abs(d[1]) * 2.54, abs(d[0]) * 2.54)   # 側面に沿った方向
        grp = [(num, X, Y)]
        for sgn in (1, -1):
            cx, cy = X, Y
            while True:
                cx, cy = round(cx + sgn * step[0], 2), round(cy + sgn * step[1], 2)
                m = [e for e in ends if e[1] == net and e[4] == d and abs(e[2] - cx) < 0.01 and abs(e[3] - cy) < 0.01]
                if not m: break
                grp.append((m[0][0], cx, cy))
        grp.sort(key=lambda t: (t[1], t[2]))
        pts = []
        for n_, gx, gy in grp:
            gx2, gy2 = round(gx + d[0] * stub, 2), round(gy + d[1] * stub, 2)
            wire(gx, gy, gx2, gy2, (ref, unit, n_)); pts.append((gx2, gy2)); done.add(n_)
        for k_ in range(len(pts) - 1):
            wire(*pts[k_], *pts[k_ + 1], (ref, unit, "chain", grp[k_][0]))
            if 0 < k_: junction(*pts[k_], (ref, unit, "jc", grp[k_][0]))
        if len(pts) > 2: junction(*pts[-2], (ref, unit, "jc2", grp[-2][0]))
        # 電源記号の位置：横向きのピンは、列の端から直角に 1 マス出して立てる（隣のピンが無い側）
        kk = (ref, unit, "pw", grp[0][0])
        if d[1] == 0:
            dirn = 1 if net == "GND" else -1          # GND は下、他は上に立てる（記号が逆さにならない向き）
            ex, ey = pts[-1] if dirn == 1 else pts[0]
            pinx = round(ex - d[0] * stub, 2)
            blocked = any(abs(px_ - pinx) < 0.01 and 0 < (py_ - ey) * dirn <= 7.63 and dd == d for px_, py_, dd in allpins)
            if not blocked:
                ny = round(ey + dirn * 2.54, 2)
                wire(ex, ey, ex, ny, kk); label(net, ex, ny, (0, dirn), kk); continue
            # 隣のピンが近い：隣のラベルより外まで横に引き出す
            ex, ey = pts[0]
            ex2 = round(ex + d[0] * 12.7, 2); wire(ex, ey, ex2, ey, kk); label(net, ex2, ey, d, kk); continue
        label(net, *pts[0], d, kk)
    if vis is None:
        vis = {"Reference": (0, -3.81), "Value": (0, 3.81)} if a in (90, 270) else {"Reference": (3.81, -1.27), "Value": (3.81, 1.27)}
    symbol_inst(lib_id, x, y, a, unit, ref, flat, [p[0] for p in pins], (ref, unit), vis=vis, rotation=a)
    placed_refs.append((ref, lib_id, unit))

def connect_direct():
    for name, pts in DIRECT.items():
        assert len(pts) >= 2, name
        for (x0, y0, k0, _), (x1, y1, k1, _) in zip(pts, pts[1:]):
            if x0 == x1 or y0 == y1:
                wire(x0, y0, x1, y1, ("d", k0, k1))
            else:   # L 字
                wire(x0, y0, x0, y1, ("d1", k0, k1)); wire(x0, y1, x1, y1, ("d2", k0, k1))
        if any(p[3] for p in pts):   # 他の場所とラベルでつながるネット：最初のピン端に 1 つだけラベル
            label(name, pts[0][0], pts[0][1], (-1, 0), ("dl", name))

def text(t, x, y, size=2.0):
    items.append(f'\t(text {q(t)}\n\t\t(exclude_from_sim no)\n\t\t(at {x} {y} 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size} {size})\n\t\t\t\t(bold yes)\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n\t\t(uuid "{uid("txt", t)}")\n\t)\n')

def pwrflag(net, x, y, n):
    lid = "power:PWR_FLAG"
    if lid not in used_libs: used_libs[lid] = flatten("power", "PWR_FLAG")
    flat = used_libs[lid]
    x, y = g(x), g(y)
    symbol_inst(lid, x, y, 0, 1, f"#FLG{n:02d}", flat, ["1"], ("flg", n), vis={"Value": (0, -3.81)})
    wire(x, y, x, y + 2.54, ("flg", n))
    label(net, x, round(y + 2.54, 2), (0, 1), ("flg", n))
    netlist[(f"#FLG{n:02d}", "1")] = net

# 2 端子部品を縦（ピン1 上）または横（ピン1 左）に置く
def two(ref, lid, x, y, n1, n2, horiz=False):
    place(ref, lid, x, y, 90 if horiz else 0, {"1": n1, "2": n2})

W = "Connector_Wire:SolderWire-0.75sqmm_1x02_P4.8mm_D1.25mm_OD2.3mm"

# ================================================================ 1. 電源入力
text("1. 電源入力（DC ジャック → ヒューズ → 逆接続保護 → 電源スイッチ → +24V）", 20, 22)
place("J1", "Connector_Generic:Conn_01x02", 30, 40, 0, {"1": "VIN_RAW", "2": "GND"})
two("F1", "amp:F_MF-563_T4A", 60, 37, "VIN_RAW", "VIN_F", horiz=True)
place("D1", "amp:D_SS54", 85, 42, 270, {"1": "VIN_F", "2": "GND"})
place("J2", "Connector_Generic:Conn_01x02", 110, 40, 0, {"1": "+24V", "2": "VIN_F"})  # スイッチの 2 線は向きなし。+24V を上にして記号を立てる
two("R30", "amp:R_10k_1206", 140, 42, "+24V", "LED_A")
place("J3", "Connector_Generic:Conn_01x02", 160, 40, 0, {"1": "LED_A", "2": "GND"})
text("J1: DC ジャック（パネル）への線  J2: 電源スイッチ（パネル）への線  J3: 電源 LED（パネル、XH）", 20, 62, 1.27)

# ================================================================ 2. 入力・差動受け
text("2. 4.4mm バランス入力 → 差動受け（NE5532、0.3 倍）→ ボリューム", 20, 76)
place("J4", "amp:Jack_4.4mm_NBA1-24-001", 30, 112, 0,
      {"T": "IN_LP", "R1": "IN_LN", "R2": "IN_RP", "R3": "IN_RN", "S": "GND", "B": None, "TC": None},
      vis={"Reference": (-5.08, -15.24), "Value": (-5.08, -12.7)})
for i, n in enumerate(["IN_LP", "IN_LN", "IN_RP", "IN_RN"]):
    two(f"R{1+i}", "amp:R_100k_0603", 65 + i * 12.7, 100, n, "GND")
    place(f"C{1+i}", "amp:CP_22u_35V_SMD", 65 + i * 12.7, 125, 0, {"1": "AC_" + n[3:], "2": n})
# 差動受け L（U1A）・R（U1B）
for ch, u, x0, pins in [("L", 1, 152, ("3", "2", "1")), ("R", 2, 152, ("5", "6", "7"))]:
    y0 = 100 if ch == "L" else 145
    two(f"R{10 if ch=='L' else 14}", "amp:R_10k_0.1%_0603", x0 - 25, y0 - 5, f"AC_{ch}P", f"D{ch}_P", horiz=True)
    two(f"R{11 if ch=='L' else 15}", "amp:R_3k_0.1%_0603", x0 - 25, y0 - 17.78, f"D{ch}_P", "VREF", horiz=True)
    two(f"R{12 if ch=='L' else 16}", "amp:R_10k_0.1%_0603", x0 - 25, y0 + 5, f"AC_{ch}N", f"D{ch}_N", horiz=True)
    two(f"R{13 if ch=='L' else 17}", "amp:R_3k_0.1%_0603", x0 + 10, y0 + 15, f"D{ch}_N", f"PRE_{ch}", horiz=True)
    place("U1", "amp:NE5532DR", x0, y0, 0, {pins[0]: f"D{ch}_P", pins[1]: f"D{ch}_N", pins[2]: f"PRE_{ch}"}, unit=u,
          vis={"Reference": (2.54, -5.08), "Value": (2.54, 5.08)})
    place(f"C{5 if ch=='L' else 6}", "amp:CP_22u_35V_SMD", x0 + 30, y0, 90, {"1": f"PRE_{ch}", "2": f"VOL_{ch}_TOP"})
place("J5", "Connector_Generic:Conn_01x05", 228, 122, 0,
      {"1": "VOL_L_TOP", "2": "VOL_L_W", "3": "GND", "4": "VOL_R_TOP", "5": "VOL_R_W"})
text("J5: ボリューム ALPS RK16312A0B85（パネル、XH 5P）1=L上端 2=Lワイパー 3=GND（両連の下端）4=R上端 5=Rワイパー", 20, 172, 1.27)

# ================================================================ 3. オペアンプ電源・中点電圧
text("3. オペアンプ電源（100Ω 2512＋220µF）と中点電圧 VREF（約 11.5V）", 20, 190)
two("R20", "amp:R_100R_2512", 40, 210, "+24V", "OPA_VCC", horiz=True)
place("C10", "amp:CP_220u_35V_THT", 65, 215, 0, {"1": "OPA_VCC", "2": "GND"})
two("C11", "amp:C_100n_0603", 80, 215, "OPA_VCC", "GND")
place("U1", "amp:NE5532DR", 100, 215, 0, {"8": "OPA_VCC", "4": "GND"}, unit=3, vis={"Reference": (5.08, -2.54), "Value": (5.08, 2.54)})
two("R21", "amp:R_10k_0603", 125, 207, "OPA_VCC", ("W", "VREF", 1))
two("R22", "amp:R_10k_0603", 125, 220.97, ("W", "VREF", 1), "GND")
place("C12", "amp:CP_22u_35V_SMD", 145, 215, 0, {"1": "VREF", "2": "GND"})

# ================================================================ 4. ポップ音対策・5V
text("4. ポップ音対策（78L05 ＋ TPS3808 → SDZ、PVCC 約17.8V で切替、遅延 約1.9 秒）", 20, 245)
place("U3", "amp:78L05_SOT89", 45, 265, 0, {"3": "+24V", "1": "+5V", "2": "GND"}, vis={"Reference": (0, -6.35), "Value": (0, -3.81)})
two("C20", "amp:C_1u_0603", 25, 268, "+24V", "GND")
two("C21", "amp:C_1u_0603", 65, 268, "+5V", "GND")
place("U4", "amp:TPS3808G01DRV", 110, 265, 0, {"1": "+5V", "2": "SENSE", "3": "CT", "4": None, "5": "GND", "6": "SDZ", "7": "GND"},
      vis={"Reference": (2.54, -15.24), "Value": (2.54, -12.7)})
two("C22", "amp:C_100n_0603", 85, 285, "+5V", "GND")
two("R23", "amp:R_430k_0603", 140, 262, "+24V", ("W", "SENSE", 1))
two("R24", "amp:R_10k_0603", 140, 275.97, ("W", "SENSE", 1), "GND")
two("C23", "amp:C_330n_25V_0603", 155, 280, "CT", "GND")
two("R25", "amp:R_10k_0603", 170, 268, "+5V", "SDZ")

# ================================================================ 5. パワーアンプ
text("5. パワーアンプ TPA3128D2（EVM SLOU457 どおり、20dB、BTL、400kHz）", 240, 22)
UX, UY = 300, 110
tpa = {"18": "+24V", "19": "+24V", "31": "+24V", "32": "+24V", "17": "+24V",
       "1": "GND", "12": "GND", "13": "GND", "14": "GND", "15": "GND",
       "2": "SDZ", "3": "SDZ", "6": "GVDD", "7": "GVDD", "8": "GAIN", "16": "SYNC",
       "4": "RINP", "5": "RINN", "10": "LINP", "11": "LINN",
       "24": "BSPL", "23": "OUTPL", "21": "OUTNL", "20": "BSNL",
       "30": "BSPR", "29": "OUTPR", "27": "OUTNR", "26": "BSNR",
       "9": "GND", "22": "GND", "25": "GND", "28": "GND", "33": "GND"}
place("U2", "amp:TPA3128D2DAP", UX, UY, 0, tpa, vis={"Reference": (-7.62, -26.67), "Value": (5.08, -26.67)})
# 入力
two("C30", "amp:C_1u_0805", 245, 60, "VOL_L_W", "LINP", horiz=True)
two("C31", "amp:C_1u_0805", 245, 72, "LINN", "GND", horiz=True)
two("C32", "amp:C_1u_0805", 245, 84, "VOL_R_W", "RINP", horiz=True)
two("C33", "amp:C_1u_0805", 245, 96, "RINN", "GND", horiz=True)
# 設定
two("R31", "amp:R_5k6_0603", 245, 150, "GAIN", "GND")
two("C34", "amp:C_1u_0805", 258, 150, "GVDD", "GND")
two("R32", "amp:R_4k7_0603", 272, 150, "SYNC", ("W", "SYNC_RC"))
two("C35", "amp:C_47p_0603", 272, 163, ("W", "SYNC_RC"), "GND")
# 電源
for i, (lid, n) in enumerate([("amp:CP_220u_35V_THT", "C36"), ("amp:CP_220u_35V_THT", "C37"), ("amp:C_100n_0603", "C38"),
                              ("amp:C_100n_0603", "C39"), ("amp:C_1n_0603", "C40"), ("amp:C_1n_0603", "C41"),
                              ("amp:C_10u_1210", "C42"), ("amp:C_1u_0603", "C43")]):
    place(n, lid, 245 + i * 12.7, 200, 0, {"1": "+24V", "2": "GND"})
text("C36・C38・C40：PVCC 18/19 ピン側   C37・C39・C41：PVCC 31/32 ピン側   C42・C43：AVCC（17 ピン）", 240, 215, 1.27)
# ブートストラップ
for i, (bs, out) in enumerate([("BSPL", "OUTPL"), ("BSNL", "OUTNL"), ("BSPR", "OUTPR"), ("BSNR", "OUTNR")]):
    two(f"C{44+i}", "amp:C_220n_0603", 245 + i * 12.7, 235, bs, out)
# 出力（各出力：スナバ → コイル → 0.68µF・0.01µF+3.3Ω）
OUTS = [("OUTPL", "SPK_LP"), ("OUTNL", "SPK_LN"), ("OUTPR", "SPK_RP"), ("OUTNR", "SPK_RN")]
for i, (o, spk) in enumerate(OUTS):
    y0 = 45 + i * 42
    sfx = o[3:]
    two(f"C{50+i}", "amp:C_330p_0603", 350, y0, o, ("W", f"SNB_{sfx}"))
    two(f"R{40+i}", "amp:R_10R_0805", 350, y0 + 12.7, ("W", f"SNB_{sfx}"), "GND")
    place(f"L{1+i}", "amp:L_10u_SRP1265A", 375, y0, 90, {"1": o, "2": spk})
    two(f"C{54+i}", "amp:C_680n_1206", 400, y0 + 5, spk, "GND")
    two(f"C{58+i}", "amp:C_10n_0603", 415, y0 + 5, spk, ("W", f"ZB_{sfx}"))
    two(f"R{44+i}", "amp:R_3R3_0603", 415, y0 + 17.7, ("W", f"ZB_{sfx}"), "GND")
place("J6", "Connector_Generic:Conn_01x02", 450, 70, 0, {"1": "SPK_LP", "2": "SPK_LN"})
place("J7", "Connector_Generic:Conn_01x02", 450, 150, 0, {"1": "SPK_RP", "2": "SPK_RN"})
text("J6: スピーカー L（+/−）  J7: スピーカー R（+/−）  BTL：− 端子は GND ではない", 340, 215, 1.27)

# PWR_FLAG（コネクタや抵抗から来る電源をERC に教える）
pwrflag("GND", 200, 255, 1)
pwrflag("+24V", 215, 255, 2)
pwrflag("OPA_VCC", 230, 255, 3)

# ------------------------------------------------------------ フットプリントの上書き（コネクタ）
FP_OVERRIDE = {"J1": W, "J2": W, "J6": W, "J7": W,
               "J3": "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
               "J5": "Connector_JST:JST_XH_B5B-XH-A_1x05_P2.50mm_Vertical"}
VALUE_OVERRIDE = {"J1": "DC_IN", "J2": "POWER_SW", "J3": "LED", "J5": "VOLUME", "J6": "SPK_L", "J7": "SPK_R"}

connect_direct()
body = "".join(items)
for ref, fp in FP_OVERRIDE.items():
    # 該当シンボルの Footprint と Value を差し替える
    pat = re.compile(r'(\t\(symbol\n\t\t\(lib_id "Connector_Generic:[^"]+"\)\n(?:(?!\n\t\)\n).)*?\(property "Reference" "%s"\n(?:(?!\n\t\)\n).)*?\(property "Value" ")([^"]*)("(?:(?!\n\t\)\n).)*?\(property "Footprint" ")([^"]*)(")' % ref, re.S)
    body, k = pat.subn(lambda m: m.group(1) + VALUE_OVERRIDE[ref] + m.group(3) + fp + m.group(5), body)
    assert k == 1, ref

libsyms = "\t(lib_symbols\n" + "".join(used_libs[k] for k in sorted(used_libs)) + "\t)\n"
sch = (f'(kicad_sch\n\t(version 20250610)\n\t(generator "amp_gen_sch")\n\t(generator_version "10.0")\n\t(uuid "{ROOT}")\n\t(paper "A2")\n'
       f'\t(title_block\n\t\t(title "NS-B210 用 D級アンプ（TPA3128D2）")\n\t\t(date "2026-12-15")\n\t\t(rev "0.1")\n'
       f'\t\t(comment 1 "回路: docs/circuit.md / 部品: docs/bom.md / gen_sch.py で生成")\n\t)\n'
       + libsyms + body +
       f'\t(sheet_instances\n\t\t(path "/"\n\t\t\t(page "1")\n\t\t)\n\t)\n\t(embedded_fonts no)\n)\n')
io.open(os.path.join(HERE, "amp.kicad_sch"), "w", encoding="utf-8", newline="\n").write(sch)
# 意図した接続（検証用）。AMP_SCRATCH があればそこへ書く
json.dump({f"{r}:{p}": n for (r, p), n in netlist.items()}, open(os.path.join(os.environ.get("AMP_SCRATCH", HERE), "intended_nets.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("symbols", len(placed_refs), "lib", len(used_libs))
