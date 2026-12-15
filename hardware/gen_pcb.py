# 基板（amp.kicad_pcb）を生成するスクリプト。外形・部品配置・配線・ベタ・GND ビアまで作る。
#
# 使い方（KiCad 付属の Python で。pcbnew モジュールを使う）:
#   "C:/Program Files/KiCad/10.0/bin/python.exe" -I -X utf8 gen_pcb.py
#   回路図 amp.kicad_sch から kicad-cli でネットリストを書き出し、部品・ネットはそれに従う。
#
# 座標は基板の左後ろの角を原点にした mm（x：前から見て左→右、y：後ろの端→前）。
# 配置と配線の考え方は docs/pcb-layout.md。IC まわりは TI の評価基板 SLOU457 と同じ考え方。
# ユーザーが KiCad で基板を編集し始めたら、以後はこのスクリプトで作り直さない（上書きになる）。
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
KI = os.environ.get("KICAD_SHARE", "C:/Program Files/KiCad/10.0/share/kicad")
SCH = os.path.join(HERE, "amp.kicad_sch")
PCB = os.path.join(HERE, "amp.kicad_pcb")

W, L = 99.6, 115.0       # 基板の幅・奥行き
OX, OY = 100.0, 50.0     # 図面（A4）上での基板の左後ろの角
AX = 57.17               # U2 の出力側の対称軸（25 番ピンの y）。L 側は R 側をこの線で折り返した位置


def my(y):
    return round(2 * AX - y, 3)


# ---------------------------------------------------------------- 配置表
# 参照番号: (x, y, 回転[度])。x, y はフットプリントの原点。回転は KiCad の向き（反時計回り）。
PLACE = {
    # --- A 入力（J4 → R1–R4、C1–C4）。左から L+・L−・R+・R−
    "J4": (11.5, 1.0, 270),   # 口が後ろ。先端が基板の端から 2.5mm 出て背面パネルの外の面とそろう
    "R1": (8.0, 21.6, 0), "R2": (14.2, 21.6, 180), "R3": (20.4, 21.6, 0), "R4": (26.6, 21.6, 0),
    "C1": (8.0, 27.0, 90), "C2": (14.2, 27.0, 90), "C3": (20.4, 27.0, 90), "C4": (26.6, 27.0, 90),
    # --- B 差動受け。内側の列（U1 側）が U1 の入力ピン、外側の列が入力・VREF
    "U1": (18.0, 45.5, 0),
    "R13": (10.8, 42.0, 180), "R12": (10.8, 43.8, 0), "R10": (10.8, 45.6, 0), "R11": (10.8, 47.4, 180),
    "C11": (21.5, 41.3, 180),
    "R17": (25.2, 43.6, 180), "R16": (25.2, 45.4, 180), "R14": (25.2, 47.2, 180), "R15": (25.2, 49.0, 0),
    "C5": (12.0, 59.5, 270), "C6": (24.0, 59.5, 270),
    # --- C オペアンプの電源 RC と VREF
    "R21": (19.1, 64.8, 0), "R22": (23.9, 64.8, 0), "C12": (20.25, 71.0, 0),
    "R20": (12.0, 72.5, 0), "C10": (15.75, 79.5, 0),
    # --- LED・ボリュームのコネクタ
    "R30": (8.2, 82.5, 270), "J3": (8.2, 90.0, 0), "J5": (17.5, 90.0, 0),
    # --- U2 と左側（入力・設定ピン）の部品。U2 のピンにつながるパッドが右（IC 側）
    "U2": (43.0, 57.5, 0),    # 1 番ピンが左上（左後ろ）
    "C32": (33.6, 52.1, 0), "C33": (33.6, 54.15, 180), "C34": (33.6, 56.2, 180), "R31": (33.6, 58.05, 180),
    "C30": (33.6, 60.1, 0), "C31": (33.6, 62.15, 180), "R32": (33.6, 64.15, 180), "C35": (33.6, 65.85, 0),
    # --- H ポップ音対策（U2 の 2・3 番ピンのすぐ後ろ）
    "R26": (36.9, 50.25, 0), "C24": (37.725, 47.9, 90),
    "U4": (33.6, 47.5, 0), "R25": (36.075, 45.7, 270), "C22": (33.0, 45.2, 0), "C23": (33.0, 49.9, 0),
    "R23": (30.6, 44.0, 270), "R24": (30.6, 47.9, 270),
    "U3": (34.5, 41.5, 180), "C20": (39.5, 39.3, 90), "C21": (39.5, 43.7, 270),
    # --- U2 の右側、R チャンネル（L チャンネルは AX で折り返し）
    "C41": (46.9, 50.85, 180), "C39": (46.9, 49.15, 180),      # 31・32 番 PVCC（1nF がピンに近い）
    "C46": (48.8, 54.1, 270),                                   # BSPR（30）– OUTPR（29）
    "C47": (49.2, 56.95, 0),                                    # BSNR（26）– OUTNR（27）
    "C52": (53.4, 49.12, 90), "R42": (53.4, 45.8, 90),          # OUTPR のスナバ
    "C53": (55.6, 54.25, 90), "R43": (58.2, 54.0, 0),           # OUTNR のスナバ
    "C37": (61.6, 50.35, 90),                                   # 大容量。+ が裏面の +24V の帯の上
    # --- L チャンネル
    "C40": (46.9, 64.15, 180), "C38": (46.9, 65.85, 180),      # 18・19 番 PVCC
    "C43": (46.9, 67.55, 180), "C42": (50.2, 68.9, 270),        # 17 番 AVCC
    "C45": (48.8, my(54.1), 90),                                # BSNL（20）– OUTNL（21）
    "C44": (52.3, 57.4, 0),                                     # BSPL（24）– OUTPL（23）
    "C51": (53.4, my(49.12), 270), "R41": (53.4, my(45.8), 270),  # OUTNL のスナバ
    "C50": (55.6, 60.175, 270), "R40": (58.2, 60.7, 0),         # OUTPL のスナバ
    "C36": (61.6, my(50.35), 270),
    # --- インダクタ 2×2。パッド 1（IC 側）が内向き
    "L3": (62.0, 36.5, 90), "L4": (76.5, 38.8, 90),             # 後ろ：OUTPR・OUTNR
    "L2": (62.0, my(36.5), 270), "L1": (76.5, my(38.8), 270),   # 前：OUTNL・OUTPL
    # --- 出力フィルタとスピーカー線（R は後ろ、L は前）
    "C56": (60.0, 27.0, 180), "C60": (60.2, 24.6, 180), "R46": (57.1, 24.6, 180),
    "C57": (78.0, 29.0, 0), "C61": (77.3, 26.5, 0), "R47": (80.5, 26.5, 0),
    "J7": (66.9, 22.0, 0),
    "C55": (60.0, my(27.0), 180), "C59": (60.2, my(24.6), 180), "R45": (57.1, my(24.6), 180),
    "C54": (78.0, my(29.0), 0), "C58": (77.3, my(26.5), 0), "R44": (80.5, my(26.5), 0),
    "J6": (71.7, my(22.0), 180),
    # --- 電源の入口（右端）
    "J1": (86.9, 20.0, 0), "F1": (89.3, 25.5, 270), "D1": (89.5, 52.3, 180), "J2": (91.7, AX, 180),
}

# シルクの参照番号の位置（既定の位置だとほかのシルクやパッドに重なるもの）
REF_AT = {"J4": (19.5, 12.0), "C37": (66.5, 45.2), "C36": (66.5, my(45.2)),
          "C10": (21.2, 83.6), "C12": (26.3, 75.6)}

# シルクの文字（手はんだの線・コネクタの向き）: (x, y, 文字, 大きさ)
SILK = [
    (84.6, 16.0, "DC24V", 1.0), (86.4, 22.9, "+", 1.0), (93.2, 22.9, "-", 1.0),
    (84.6, 61.2, "POWER SW", 1.0),
    (58.0, 20.6, "SPK R", 1.0), (66.4, 18.9, "+", 1.0), (71.2, 18.9, "-", 1.0),
    (58.0, 94.9, "SPK L", 1.0), (66.4, 96.4, "-", 1.0), (71.2, 96.4, "+", 1.0),
    (10.6, 86.0, "LED", 0.9), (7.8, 86.0, "+", 0.9),
    (25.5, 86.0, "VOL", 0.9),
    (5.6, 110.5, "NS-B210 AMP  TPA3128D2  Rev 0.3", 1.2),
]

# 線幅の決まり（net class）。ラベルのないネットは KiCad が自動で名前を付ける（Net-(U2-OUTPR) など）ので、
# そのネットに含まれるピンで指定し、実際のネット名に合わせたパターンを書き込む
NETCLASSES = [
    # 名前, 線幅, クリアランス, ビア径, ビア穴, ピン。クリアランスは IC のピンの間（0.25mm）に合わせて 0.2mm
    ("Power", 2.0, 0.2, 0.8, 0.4, ["J1:1", "F1:2", "J2:2"]),                     # 入口〜ヒューズ〜スイッチ〜+24V
    ("Output", 1.6, 0.2, 0.8, 0.4, ["U2:21", "U2:23", "U2:27", "U2:29",          # IC の出力〜インダクタ
                                    "J6:1", "J6:2", "J7:1", "J7:2"]),           # インダクタ〜スピーカー線
]


# ---------------------------------------------------------------- ネットリストの読み込み
def sexpr(t):
    toks = re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+', t)
    st = [[]]
    for k in toks:
        if k == "(":
            st.append([])
        elif k == ")":
            x = st.pop()
            st[-1].append(x)
        else:
            st[-1].append(k[1:-1].replace('\\"', '"').replace("\\\\", "\\") if k.startswith('"') else k)
    return st[0][0]


def kids(n, key):
    return [c for c in n if isinstance(c, list) and c and c[0] == key]


def kid(n, key):
    r = kids(n, key)
    return r[0] if r else None


def read_netlist():
    cli = os.environ.get("KICAD_CLI") or shutil.which("kicad-cli") or "C:/Program Files/KiCad/10.0/bin/kicad-cli.exe"
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "amp.net")
        subprocess.run([cli, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", out, SCH], check=True)
        with open(out, encoding="utf-8") as f:
            n = sexpr(f.read())
    comps = []
    for c in kids(kid(n, "components"), "comp"):
        fields = {}
        for fl in kids(kid(c, "fields") or [], "field"):
            fields[kid(fl, "name")[1]] = fl[2] if len(fl) > 2 else ""
        comps.append({
            "ref": kid(c, "ref")[1], "value": kid(c, "value")[1], "fp": kid(c, "footprint")[1],
            "fields": fields, "uuid": kid(c, "tstamps")[1],
            "sheet": kid(kid(c, "sheetpath"), "tstamps")[1],
        })
    nets = []
    for nt in kids(kid(n, "nets"), "net"):
        nets.append((kid(nt, "name")[1], [(kid(nd, "ref")[1], kid(nd, "pin")[1]) for nd in kids(nt, "node")]))
    return comps, nets


# ---------------------------------------------------------------- 道具
mm = pcbnew.FromMM


def P(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def fp_lib_dirs():
    dirs = {}
    with open(os.path.join(HERE, "fp-lib-table"), encoding="utf-8") as f:
        for name, uri in re.findall(r'\(name "([^"]+)"\)\s*\(type "[^"]*"\)\s*\(uri "([^"]+)"\)', f.read()):
            dirs[name] = uri.replace("${KIPRJMOD}", HERE)
    return dirs


def load_fp(libid, dirs):
    lib, name = libid.split(":", 1)
    path = dirs.get(lib, os.path.join(KI, "footprints", lib + ".pretty"))
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        sys.exit(f"フットプリントが見つからない: {libid}（{path}）")
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def rect(board, layer, x0, y0, x1, y1, width=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_RECT)
    s.SetStart(P(x0, y0))
    s.SetEnd(P(x1, y1))
    s.SetLayer(layer)
    s.SetWidth(mm(width))
    board.Add(s)


def text(board, layer, x, y, t, size=1.2):
    s = pcbnew.PCB_TEXT(board)
    s.SetText(t)
    s.SetPosition(P(x, y))
    s.SetLayer(layer)
    s.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    s.SetTextThickness(mm(size * 0.15))
    s.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    board.Add(s)


def polygon_zone(board, pts, layers, net=None, rule=False):
    z = pcbnew.ZONE(board)
    ls = pcbnew.LSET()
    for la in layers:
        ls.AddLayer(la)
    z.SetLayerSet(ls)
    o = z.Outline()
    o.NewOutline()
    for x, y in pts:
        o.Append(P(x, y))
    if rule:
        z.SetIsRuleArea(True)
    if net is not None:
        z.SetNet(net)
    board.Add(z)
    return z


def box(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


# ---------------------------------------------------------------- 配線
F, B = pcbnew.F_Cu, pcbnew.B_Cu


class Router:
    """配線を書き込む道具。点は (x, y) か "参照番号.パッド"（パッドの中心）で指定する。"""

    def __init__(self, board, fps, netinfo):
        self.board, self.fps, self.netinfo = board, fps, netinfo
        self.gnd = netinfo["GND"]
        self.gnd_vias = []

    def pads(self, name):
        ref, num = name.split(".", 1)
        r = [pd for pd in self.fps[ref].Pads() if pd.GetNumber() == num]
        if not r:
            sys.exit(f"パッドがない: {name}")
        return r

    def xy(self, pd):
        p = pd.GetPosition()
        return (pcbnew.ToMM(p.x) - OX, pcbnew.ToMM(p.y) - OY)

    def resolve(self, pts):
        """文字列の点をパッドの座標に直す。同じ番号のパッドが複数あるときは、隣の点に近いほうを選ぶ。"""
        out, net = [None] * len(pts), None
        for i, p in enumerate(pts):
            if not isinstance(p, str):
                out[i] = (float(p[0]), float(p[1]))
        for i, p in enumerate(pts):
            if isinstance(p, str):
                cands = self.pads(p)
                net = net or cands[0].GetNet()
                near = next((out[j] for j in (i + 1, i - 1) if 0 <= j < len(pts) and out[j]), None)
                c = [self.xy(pd) for pd in cands]
                out[i] = min(c, key=lambda q: math.dist(q, near)) if near and len(c) > 1 else c[0]
        return out, net

    def T(self, w, layer, *pts, net=None):
        """折れ線の配線。ネットは最初に出てくるパッドのもの（net で名前を指定してもよい）。"""
        xy, n = self.resolve(pts)
        n = self.netinfo[net] if net else n
        if n is None:
            sys.exit(f"ネットが決まらない配線: {pts}")
        for a, b in zip(xy, xy[1:]):
            if math.dist(a, b) < 1e-6:
                continue
            t = pcbnew.PCB_TRACK(self.board)
            t.SetStart(P(*a))
            t.SetEnd(P(*b))
            t.SetWidth(mm(w))
            t.SetLayer(layer)
            t.SetNet(n)
            self.board.Add(t)

    def via(self, x, y, net, d=0.6, h=0.3):
        v = pcbnew.PCB_VIA(self.board)
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(F, B)
        v.SetPosition(P(x, y))
        v.SetDrill(mm(h))
        v.SetWidth(F, mm(d))
        v.SetNet(self.netinfo[net] if isinstance(net, str) else net)
        self.board.Add(v)

    def G(self, *xys, d=0.6, h=0.3):
        """GND のビア。"""
        for x, y in xys:
            self.via(x, y, self.gnd, d, h)
            self.gnd_vias.append((x, y))

    def net_of(self, name):
        return self.pads(name)[0].GetNet()


def route(r):
    T, G = r.T, r.G
    S = 0.3     # 信号線の幅

    # ============================================================ U2 の GND ピン → 放熱パッド（33 番）
    for pin in (1, 9, 12, 13, 14, 15):
        x, y = r.xy(r.pads(f"U2.{pin}")[0])
        T(0.3, F, (x, y), (40.7, y), net="GND")
    for pin in (22, 25, 28):
        x, y = r.xy(r.pads(f"U2.{pin}")[0])
        T(0.3, F, (x, y), (45.3, y), net="GND")

    # ============================================================ U2 の出力（R チャンネル。ピンの近くは細く、離れてから太く）
    # OUTPR（29）: C46 → 斜めに後ろへ → L3
    T(0.4, F, "U2.29", (48.0, 54.58), (48.4, 54.875), "C46.2")
    T(0.3, F, "U2.30", (47.95, 53.92), (48.4, 53.47), "C46.1")
    T(1.0, F, "C46.2", (49.7, 54.875), (51.7, 52.875))
    T(1.6, F, (51.7, 52.875), (61.0, 43.575), "L3.1", net=r.net_of("U2.29").GetNetname())
    T(0.5, F, "C52.1", (53.9, 50.675))
    T(0.4, F, "C52.2", "R42.1")
    # OUTNR（27）: まっすぐ右へ → L4
    T(0.4, F, "U2.27", (50.4, 55.88))
    T(0.4, F, "C47.2", (49.975, 55.88))
    T(0.3, F, "U2.26", (47.9, 56.53), (48.2, 56.8), "C47.1")
    T(1.0, F, (50.4, 55.88), (54.4, 55.88), net=r.net_of("U2.27").GetNetname())
    T(1.6, F, (54.4, 55.88), (70.5, 55.88), (76.5, 49.88), "L4.1", net=r.net_of("U2.27").GetNetname())
    T(0.5, F, "C53.1", (55.6, 55.88))
    T(0.4, F, "C53.2", (56.2, 54.0), "R43.1")

    # ============================================================ U2 の出力（L チャンネル）
    # OUTNL（21）: C45 → 斜めに前へ → L2
    T(0.4, F, "U2.21", (48.0, 59.78), (48.4, 59.465), "C45.2")
    T(0.3, F, "U2.20", (47.95, 60.42), (48.4, 60.87), "C45.1")
    T(1.0, F, "C45.2", (49.7, my(54.875)), (51.7, my(52.875)))
    T(1.6, F, (51.7, my(52.875)), (61.0, my(43.575)), "L2.1", net=r.net_of("U2.21").GetNetname())
    T(0.5, F, "C51.1", (53.9, my(50.675)))
    T(0.4, F, "C51.2", "R41.1")
    # OUTPL（23）: まっすぐ右へ → L1。BSPL（24）の線が上を通るので、OUTPL は 0.3mm 前へずらして太くする
    T(0.4, F, "U2.23", (50.3, 58.47), (50.6, 58.77), (51.0, 58.77))
    T(0.25, F, "U2.24", (50.6, 57.83), (51.0, 57.5), "C44.1")
    T(1.0, F, (51.0, 58.77), (54.2, 58.77), net=r.net_of("U2.23").GetNetname())
    T(0.4, F, "C44.2", (53.075, 58.77))
    T(1.6, F, (54.2, 58.77), (70.5, 58.77), (76.5, 64.77), "L1.1", net=r.net_of("U2.23").GetNetname())
    T(0.5, F, "C50.1", (55.6, 58.77))
    T(0.4, F, "C50.2", (56.2, 60.7), "R40.1")

    # ============================================================ 出力フィルタ → スピーカー線
    T(1.6, F, "L3.2", (62.0, 24.6), (64.6, 22.0), "J7.1")
    T(0.6, F, "C60.1", (62.0, 24.6))
    T(0.4, F, "C60.2", "R46.1")
    T(1.6, F, "L4.2", (76.5, 26.8), (71.7, 22.0))
    T(0.4, F, "C61.2", "R47.1")
    T(1.6, F, "L2.2", (62.0, my(24.6)), (64.6, my(22.0)), "J6.2")
    T(0.6, F, "C59.1", (62.0, my(24.6)))
    T(0.4, F, "C59.2", "R45.1")
    T(1.6, F, "L1.2", (76.5, my(26.8)), (71.7, my(22.0)))
    T(0.4, F, "C58.2", "R44.1")

    # ============================================================ 電源の入口
    T(2.0, F, "J1.1", (86.9, 23.1), "F1.1")
    T(2.0, F, "F1.2", (91.6, 49.6), (91.6, 52.3), "J2.1")
    T(1.0, F, "D1.1", (91.6, 52.3))

    # ============================================================ PVCC のビア（裏面の +24V の帯へ）
    for x in (49.0, 50.0):
        for y in (49.3, 50.4, 51.5):
            r.via(x, y, "+24V", 0.8, 0.4)
            r.via(x, my(y), "+24V", 0.8, 0.4)
    # パスコンの GND → 放熱パッド
    T(0.4, F, "C41.2", (45.3, 51.5), (45.0, 52.3))
    T(0.4, F, "C40.2", (45.3, 63.5), (45.0, 62.7))
    G((44.9, 49.2), (44.9, 50.8), (44.9, 64.2), (44.9, 65.9), (44.9, 67.6))
    T(0.4, F, "C39.2", (44.9, 49.2))
    T(0.4, F, "C38.2", (44.9, 65.9))
    T(0.4, F, "C43.2", (44.9, 67.6))
    T(0.5, F, "C42.2", (50.2, 71.9))
    G((50.2, 71.9), (48.9, 71.3))
    T(0.5, F, (50.2, 71.9), (48.9, 71.3), net="GND")

    # ============================================================ スナバ・フィルタ・保護ダイオードの GND ビア
    for sgn in (0, 1):
        f = my if sgn else (lambda y: y)
        G((54.9, f(44.89)), (51.9, f(44.89)))
        T(0.5, F, (51.9, f(44.89)), (54.9, f(44.89)), net="GND")
    G((60.3, 54.3), (60.3, 60.4))
    T(0.5, F, "R43.2", (60.3, 54.3))
    T(0.5, F, "R40.2", (60.3, 60.4))
    for sgn in (0, 1):
        f = my if sgn else (lambda y: y)
        G((57.2, f(26.4)), (57.2, f(27.6)), (80.9, f(28.4)), (80.9, f(29.6)), d=0.8, h=0.4)
        T(0.6, F, (58.525, f(27.0)), (57.2, f(26.4)), net="GND")
        T(0.6, F, (58.525, f(27.0)), (57.2, f(27.6)), net="GND")
        T(0.6, F, (79.475, f(29.0)), (80.9, f(28.4)), net="GND")
        T(0.6, F, (79.475, f(29.0)), (80.9, f(29.6)), net="GND")
        G((55.1, f(24.6)), (82.6, f(26.5)))
        T(0.4, F, (56.275, f(24.6)), (55.1, f(24.6)), net="GND")
        T(0.4, F, (81.325, f(26.5)), (82.6, f(26.5)), net="GND")
    G((85.4, 51.0), (86.6, 50.4), (87.9, 50.4), d=0.8, h=0.4)
    T(0.8, F, "D1.2", (86.6, 50.4))
    T(0.8, F, "D1.2", (85.4, 51.0))
    T(0.8, F, "D1.2", (87.9, 50.4))

    # ============================================================ U2 の左側（入力・設定ピン）
    T(0.25, F, "U2.2", (38.3, 53.28), (37.725, 52.705), "R26.2")
    T(0.3, F, "R26.2", "C24.1")
    T(0.25, F, "U2.3", (37.9, 53.92), (36.075, 52.095), "R26.1")
    T(0.25, F, "U2.4", (37.6, 54.58), (35.12, 52.1), "C32.2")
    T(0.25, F, "U2.5", (37.0, 55.22), (35.93, 54.15), "C33.1")
    T(0.3, F, "U2.6", (38.5, 55.88), (38.18, 56.2), "C34.1")
    T(0.3, F, "U2.7", (38.5, 56.53), (38.17, 56.2))
    T(0.25, F, "U2.8", (37.2, 57.17), (36.32, 58.05), "R31.1")
    T(0.25, F, "U2.10", (37.6, 58.47), (35.97, 60.1), "C30.2")
    T(0.25, F, "U2.11", (38.2, 59.12), (35.17, 62.15), "C31.1")
    T(0.25, F, "U2.16", (37.4, 62.38), (35.63, 64.15), "R32.1")
    T(0.3, F, "R32.2", (32.8, 65.0), "C35.1")
    T(0.3, F, "C35.2", (35.4, 65.85), (35.9, 66.35))
    G((35.9, 66.35))
    # C34（GVDD）と R31（GAIN）の GND はベタへ
    T(0.3, F, "C34.2", (31.9, 56.8), (31.6, 57.1))
    T(0.3, F, "R31.2", (32.0, 57.5), (31.6, 57.1))
    G((31.6, 57.1))

    # ============================================================ ポップ音対策（78L05・TPS3808）
    # +24V の細い枝：R 側の PVCC の島から後ろへ → 左へ → C20・U3 → R23
    T(0.4, F, (50.0, 49.3), (50.0, 41.0), (49.0, 40.0), (39.5, 40.0), net="+24V")
    T(0.4, F, "C20.1", (39.5, 40.0), "U3.3")
    T(0.3, F, "U3.3", (31.2, 40.0), (30.6, 40.6), "R23.1")
    # +5V
    T(0.4, F, "U3.1", (39.5, 43.0), "C21.1")
    T(0.3, F, "U3.1", (36.075, 43.5), "R25.1")
    T(0.3, F, "R25.1", (35.5, 44.3), (32.6, 44.3), (32.225, 44.675), "C22.1")
    T(0.2, F, "U4.1", (32.3, 46.6), (32.225, 46.2), "C22.1")
    # SENSE・CT
    T(0.3, F, "R23.2", "R24.1")
    T(0.2, F, "R24.1", (31.2, 47.5), "U4.2")
    T(0.2, F, "U4.3", (32.3, 48.3), (32.225, 48.7), "C23.1")
    # SDZ_DRV（RESET・FAULTZ・引き上げ）
    T(0.2, F, "U4.6", (35.2, 46.85), (35.5, 46.6), "R25.2")
    T(0.3, F, "R25.2", "R26.1")
    # GND
    T(0.25, F, "U4.7", "U4.5", (35.1, 47.5), (35.4, 47.8), (35.4, 48.35))
    G((35.4, 48.35))
    T(0.3, F, "C22.2", (34.85, 45.45))
    G((34.85, 45.45))
    T(0.3, F, "C24.2", (38.9, 46.7))
    G((38.9, 46.7), (39.5, 37.2), (40.7, 44.5), (40.4, 41.5), (33.0, 41.5), (29.4, 48.9), (34.7, 50.75))
    T(0.4, F, "C20.2", (39.5, 37.2))
    T(0.4, F, "C21.2", (40.7, 44.5))
    T(0.4, F, "U3.2", (40.4, 41.5))
    T(0.4, F, "U3.2", (33.0, 41.5))
    T(0.3, F, "R24.2", (29.4, 48.9))
    T(0.3, F, "C23.2", (34.7, 50.75))

    # ============================================================ +24V の細い枝：L 側の PVCC の島 → 前 → 左端 → R30・R20
    # アナログ部への +24V：ボリュームの線（y=93.6）から 3mm 以上離し、あいだに GND ベタを入れる
    T(0.5, F, "C43.1", (47.675, 96.5), (47.175, 97.0), (7.0, 97.0), (6.5, 96.5), (6.5, 72.5), "R20.1")
    T(0.5, F, (6.5, 81.04), "R30.1", net="+24V")
    T(0.4, F, "R30.2", "J3.1")

    # ============================================================ 入力ジャック → R1–R4・C1–C4
    T(S, F, "J4.T", (7.6, 20.0), (7.175, 20.6), "R1.1")
    T(S, F, "R1.1", (7.175, 22.5), (8.0, 23.33), "C1.2")
    T(S, F, "J4.R1", (16.9, 10.7), (17.4, 11.2), (17.4, 19.9), (15.9, 21.4), (15.5, 21.6), "R2.1")
    T(S, F, "R2.1", (15.025, 22.6), (14.5, 23.2), "C2.2")
    T(S, F, "J4.R2", (17.4, 8.0), (18.3, 8.9), (18.3, 19.6), (19.575, 20.875), "R3.1")
    T(S, F, "R3.1", (19.575, 22.6), (20.4, 23.43), "C3.2")
    T(S, F, "J4.R3", (18.0, 5.3), (19.2, 6.5), (19.2, 16.8), (22.6, 20.2), (24.7, 20.2), (25.775, 21.28), "R4.1")
    T(S, F, "R4.1", (25.775, 22.6), (26.6, 23.43), "C4.2")
    # J4 の各端子は左右に 2 本ずつ足がある（同じ端子）。裏面でつなぐ
    for pad, x0, x1, y in (("R3", 8.05, 14.95, 5.3), ("R2", 8.05, 14.95, 8.0), ("R1", 8.05, 14.95, 10.7), ("T", 9.1, 13.9, 18.5)):
        T(0.4, B, (x0, y), (x1, y), net=r.net_of("J4." + pad).GetNetname())
    G((10.0, 21.6), (12.2, 21.6), (22.4, 21.9), (28.6, 21.6))
    T(S, F, "R1.2", (10.0, 21.6))
    T(S, F, "R2.2", (12.2, 21.6))
    T(S, F, "R3.2", (22.4, 21.9))
    T(S, F, "R4.2", (28.6, 21.6))

    # ============================================================ C1–C4 → 差動受け
    T(S, F, "C1.1", (8.2, 31.5), (8.2, 45.6), "R10.1")
    T(S, F, "C2.1", (14.2, 30.9), (13.2, 31.9), (9.9, 31.9), (8.9, 32.9), (8.9, 43.8), "R12.1")
    T(S, F, "C4.1", (26.6, 30.7), (27.3, 31.4), (27.3, 45.4), "R16.1")
    # AC_RP は C4 の下（パッドの間）を通って右側へ出る
    T(0.25, F, "C3.1", (21.3, 28.5), (22.8, 27.0), (28.2, 27.0), (28.2, 47.2), "R14.1")
    # L：反転側（DL_N）・非反転側（DL_P）
    T(S, F, "R13.1", "R12.2", (12.4, 43.8), (13.46, 44.86), "U1.2")
    T(S, F, "R10.2", "R11.1")
    T(S, F, "R10.2", (12.3, 45.6), (12.84, 46.14), "U1.3")
    # R
    T(0.25, F, "R17.1", (26.025, 44.2), (25.725, 44.5), (24.675, 44.5), (24.375, 44.8), "R16.2")
    T(S, F, "R16.2", (23.4, 45.4), (22.66, 46.14), "U1.6")
    T(S, F, "R14.2", "R15.1")
    T(S, F, "R14.2", (23.4, 47.2), (23.19, 47.41), "U1.5")
    # 出力 PRE_L・PRE_R（帰還抵抗 → 1・7 番、U1 の下を通って C5・C6 へ）
    T(S, F, "R13.2", (9.975, 40.9), (10.375, 40.5), (13.6, 40.5), (15.3, 42.2), (15.3, 43.59), "U1.1")
    T(S, F, "U1.1", (16.4, 43.59), (17.0, 44.19), (17.0, 49.5), (12.0, 54.5), "C5.1")
    T(S, F, "R17.2", (23.3, 43.6), (22.04, 44.86), "U1.7")
    T(S, F, "U1.7", (19.6, 44.86), (19.0, 45.46), (19.0, 49.5), (24.0, 54.5), "C6.1")
    # 電源 OPA_VCC：C11 → 8 番、U1 の下を通って前へ。VREF の線は裏面で 3mm だけくぐる
    T(S, F, "C11.1", (22.275, 42.6), (20.47, 42.6), "U1.8")
    T(S, F, (20.47, 42.6), (18.0, 42.6), (18.0, 57.9), net=r.net_of("U1.8").GetNetname())
    r.via(18.0, 57.9, r.net_of("U1.8"))
    r.via(18.0, 61.1, r.net_of("U1.8"))
    T(0.4, B, (18.0, 57.9), (18.0, 61.1), net=r.net_of("U1.8").GetNetname())
    T(S, F, (18.0, 61.1), (18.0, 64.2), (17.64, 64.8), "R21.1", net=r.net_of("U1.8").GetNetname())
    T(0.4, F, "R21.1", (17.2, 65.6), (17.2, 68.0), (15.4, 69.8), (14.96, 70.9), "R20.2")
    T(0.4, F, "R20.2", (14.96, 74.2), (15.75, 75.0), "C10.1")
    # VREF：C5・C6 の下（パッドの間）を横に通る
    T(S, F, "R11.2", (9.975, 59.5), (26.6, 59.5), (26.6, 49.6), "R15.2")
    T(S, F, (20.25, 59.5), (20.25, 64.8), "C12.1", net="/VREF")
    T(0.4, F, "R21.2", "R22.1")
    T(0.4, F, "R22.2", (25.4, 66.4))
    G((25.4, 66.4))
    # GND
    G((13.5, 48.3), (19.6, 40.3))
    G((15.6, 55.8), (20.6, 55.8))   # U1 の出力の線に囲まれた所の表のベタを GND につなぐ
    T(S, F, "U1.4", (13.9, 47.41), (13.5, 47.8), (13.5, 48.3))
    T(S, F, "C11.2", (20.2, 40.9), (19.6, 40.3))

    # ============================================================ 差動受け → ボリューム → U2
    T(S, F, "C5.2", (12.0, 86.0), (15.4, 89.4), (16.4, 89.8), "J5.1")
    T(S, F, "C6.2", (24.0, 62.2), (25.4, 62.2), (27.0, 63.8), (27.0, 86.4), (25.2, 88.2), "J5.4")
    # ワイパー（VOL_L・VOL_R）と、その間の GND の線。J5 から前へ出て右へ回り、U2 の左の列へ
    T(S, F, "J5.5", (27.5, 91.7), (28.0, 92.2), (29.5, 92.2), (30.0, 91.7), (30.0, 52.7), (30.6, 52.1), "C32.1")
    # 基準の GND の線（REF）：ボリュームの GND（J5 の 3 番）から、INN のコンデンサ C33・C31 の GND 側だけへ引く。
    # 途中でベタにはつながない（KELVIN の禁止領域と、C33・C31 のパッドの「ベタにつながない」設定）。
    # U2 から見て、INP（ワイパー）と INN（この線）が同じ所の GND を基準にするので、GND の電位差が入力に乗らない
    T(S, F, "J5.3", (22.5, 92.4), (23.0, 92.9), (30.3, 92.9), (30.8, 92.4), (30.8, 54.15), "C33.2")
    T(0.25, F, (30.8, 58.95), (33.6, 58.95), (33.6, 62.15), "C31.2", net="GND")   # C30 の下（パッドの間）をくぐる
    T(S, F, "J5.2", (20.0, 93.0), (20.6, 93.6), (31.0, 93.6), (31.6, 93.0), (31.6, 60.5), (32.0, 60.1), "C30.1")


# ---------------------------------------------------------------- GND のビアを自動で打つ
def stitch(board, r, zones, fps):
    """両面の GND ベタがある所に、GND のビアを打つ。パッド・配線・部品の下は避ける。"""
    ToMM = pcbnew.ToMM
    keep = []   # (x0, y0, x1, y1) 避ける範囲
    for fp in fps.values():
        bb = fp.GetCourtyard(F).BBox()
        keep.append((ToMM(bb.GetLeft()) - OX, ToMM(bb.GetTop()) - OY, ToMM(bb.GetRight()) - OX, ToMM(bb.GetBottom()) - OY))

    def ok(x, y, rad):
        for x0, y0, x1, y1 in keep:
            if x0 - 0.3 < x < x1 + 0.3 and y0 - 0.3 < y < y1 + 0.3:
                return False
        if any(math.dist((x, y), g) < 1.5 for g in r.gnd_vias):
            return False
        for la in (F, B):
            for k in range(9):
                dx = rad * math.cos(k * math.pi / 4) if k else 0
                dy = rad * math.sin(k * math.pi / 4) if k else 0
                if not any(z.GetLayer() == la and z.HitTestFilledArea(la, P(x + dx, y + dy), 0) for z in zones):
                    return False
        return True

    n = 0
    # 細かく打つ所（IC のまわりと出力フィルタ）と、全体（5mm 間隔）
    pts = [(x * 0.5, y * 0.5) for x in range(60, 180) for y in range(30, 200) if x % 5 == 0 and y % 5 == 0]
    pts += [(x * 0.5, y * 0.5) for x in range(5, 196) for y in range(2, 229) if x % 10 == 0 and y % 10 == 0]
    for x, y in pts:
        if ok(x, y, 0.75):
            r.G((x, y))
            n += 1
    return n


# ---------------------------------------------------------------- 基板を作る
def main():
    comps, nets = read_netlist()
    refs = {c["ref"] for c in comps}
    missing, extra = sorted(refs - PLACE.keys()), sorted(PLACE.keys() - refs)
    if missing or extra:
        sys.exit(f"配置表と回路図が合わない。配置表にない: {missing} 回路図にない: {extra}")

    if os.path.exists(PCB):
        os.remove(PCB)
    board = pcbnew.NewBoard(PCB)
    board.SetCopperLayerCount(2)

    tb = board.GetTitleBlock()
    tb.SetTitle("NS-B210 用アンプ（TPA3128D2）")
    tb.SetRevision("0.3")
    tb.SetDate("2026-12-15")
    tb.SetComment(0, "外形・部品配置・配線は gen_pcb.py で生成")
    tb.SetComment(1, "原点＝基板の左後ろの角。x：前から見て左→右、y：後ろ→前")

    # 製造の決まり（JLCPCB の 2 層基板の能力より余裕をとる）
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(mm(1.6))
    ds.m_MinClearance = mm(0.2)
    ds.m_TrackMinWidth = mm(0.2)
    ds.m_ViasMinSize = mm(0.6)
    ds.m_ViasMinAnnularWidth = mm(0.15)
    ds.m_MinThroughDrill = mm(0.3)
    ds.m_HoleClearance = mm(0.25)
    ds.m_HoleToHoleMin = mm(0.5)
    ds.m_CopperEdgeClearance = mm(0.5)
    ds.SetAuxOrigin(P(0, 0))
    ds.SetGridOrigin(P(0, 0))
    ns = ds.m_NetSettings
    dflt = ns.GetDefaultNetclass()
    dflt.SetTrackWidth(mm(0.25))
    dflt.SetClearance(mm(0.2))
    dflt.SetViaDiameter(mm(0.6))
    dflt.SetViaDrill(mm(0.3))
    for name, tw, cl, vd, vh, pats in NETCLASSES:
        nc = pcbnew.NETCLASS(name)
        nc.SetTrackWidth(mm(tw))
        nc.SetClearance(mm(cl))
        nc.SetViaDiameter(mm(vd))
        nc.SetViaDrill(mm(vh))
        ns.SetNetclass(name, nc)
    ns.ClearNetclassPatternAssignments()
    pin_net = {f"{r}:{p}": name for name, nodes in nets for r, p in nodes}
    for name, *_, pins in NETCLASSES:
        for pin in pins:
            ns.SetNetclassPatternAssignment("^" + re.sub(r"([.^$*+?()\[\]{}|\\])", r"\\\1", pin_net[pin]) + "$", name)

    # ネット
    netinfo = {}
    for name, _ in nets:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        netinfo[name] = ni

    # 部品
    dirs = fp_lib_dirs()
    fps = {}
    for c in comps:
        fp = load_fp(c["fp"], dirs)
        fp.SetReference(c["ref"])
        fp.SetValue(c["value"])
        for k, v in c["fields"].items():
            if k == "Footprint":
                continue
            fp.SetField(k, v)
            f = fp.GetField(k)
            if k not in ("Reference", "Value"):
                f.SetLayer(pcbnew.F_Fab)
                f.SetVisible(False)
        fp.SetPath(pcbnew.KIID_PATH(c["sheet"].rstrip("/") + "/" + c["uuid"]))
        fp.SetSheetname("/")
        fp.SetSheetfile("amp.kicad_sch")
        # 部品表に入れるかは回路図に合わせる（線のパッドのフットプリントは「部品表から除外」になっている）
        attr = fp.GetAttributes() & ~pcbnew.FP_EXCLUDE_FROM_BOM
        if c["fields"].get("LCSC"):
            # JLCPCB が実装する部品。参照番号はシルクに入れず F.Fab に（小さい部品が密集してシルクが重なるため）
            fp.Reference().SetLayer(pcbnew.F_Fab)
        else:
            # LCSC 番号がない部品は手はんだ。JLCPCB の実装（座標ファイル）から外し、参照番号はシルクに残す
            attr |= pcbnew.FP_EXCLUDE_FROM_POS_FILES
        fp.SetAttributes(attr)
        x, y, rot = PLACE[c["ref"]]
        board.Add(fp)
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(P(x, y))
        if c["ref"] in REF_AT:
            fp.Reference().SetPosition(P(*REF_AT[c["ref"]]))
            fp.Reference().SetTextAngleDegrees(0)
        fps[c["ref"]] = fp
    for name, nodes in nets:
        for ref, pin in nodes:
            pads = [pd for pd in fps[ref].Pads() if pd.GetNumber() == pin]
            if not pads:
                sys.exit(f"パッドがない: {ref}-{pin}")
            for pd in pads:
                pd.SetNet(netinfo[name])

    # 外形
    rect(board, pcbnew.Edge_Cuts, 0, 0, W, L, 0.1)

    # GND のベタ（両面）。左右 2.5mm（ケースの溝）と前後 0.5mm には出さない
    # パッドとはべったりつなぐ。手はんだのスルーホールだけ、はんだが乗りやすいように熱を逃がす形にする
    gnd = netinfo["GND"]
    zones = []
    for la in (F, B):
        z = polygon_zone(board, box(2.5, 0.5, W - 2.5, L - 0.5), [la], net=gnd)
        z.SetZoneName("GND")
        zones.append(z)

    # +24V：表は U2 の PVCC ピンのまわりの島（パスコンとビア）、裏は ＞ の形の帯（評価基板と同じく裏面で供給）
    p24 = netinfo["+24V"]
    top_r = [(46.0, 53.5), (46.0, 52.38), (47.15, 52.38), (47.15, 48.4), (50.6, 48.4), (50.6, 52.3), (48.0, 52.3), (48.0, 53.5)]
    top_l = [(46.0, 60.86), (48.0, 60.86), (48.0, 62.04), (50.6, 62.04), (50.6, 66.6), (51.75, 66.6), (51.75, 68.3),
             (47.15, 68.3), (47.15, 62.6), (46.0, 62.6)]
    arm = [(48.3, 48.7), (81.3, 48.7), (88.8, 56.2), (88.8, my(56.2)), (81.3, my(48.7)), (48.3, my(48.7)),
           (48.3, my(52.1)), (79.9, my(52.1)), (84.97, AX), (79.9, 52.1), (48.3, 52.1)]
    for pts, la in ((top_r, F), (top_l, F), (arm, B)):
        z = polygon_zone(board, pts, [la], net=p24)
        z.SetZoneName("+24V")
        z.SetAssignedPriority(1)
        zones.append(z)
    for z in zones:
        z.SetLocalClearance(mm(0.3))
        z.SetMinThickness(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
        z.SetThermalReliefGap(mm(0.4))
        z.SetThermalReliefSpokeWidth(mm(0.8))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)

    # 基準の GND の線（REF）をベタから切り離す：C33・C31 の GND パッドはベタにつながず、線のまわりはベタを塗らない
    for ref in ("C33", "C31"):
        for pd in fps[ref].Pads():
            if pd.GetNumber() == "2":
                pd.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_NONE)
    for pts in (box(30.4, 53.3, 32.1, 59.6), box(32.1, 58.55, 34.0, 59.35), box(33.2, 59.35, 34.0, 62.6), box(22.9, 92.5, 31.2, 93.3)):
        z = polygon_zone(board, pts, [F], rule=True)
        z.SetZoneName("KELVIN・ベタなし")
        z.SetDoNotAllowTracks(False)
        z.SetDoNotAllowVias(False)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowFootprints(False)

    # 禁止領域：左右 2.5mm は銅箔なし、左右 5mm は部品なし
    for x0, x1 in ((0, 2.5), (W - 2.5, W)):
        z = polygon_zone(board, box(x0, 0, x1, L), [F, B], rule=True)
        z.SetZoneName("溝・銅箔なし")
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowPads(True)
        z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowFootprints(False)
    for x0, x1 in ((0, 5), (W - 5, W)):
        z = polygon_zone(board, box(x0, 0, x1, L), [F, B], rule=True)
        z.SetZoneName("溝・部品なし")
        z.SetDoNotAllowTracks(False)
        z.SetDoNotAllowVias(False)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowZoneFills(False)
        z.SetDoNotAllowFootprints(True)

    # 高さの制限などの注記（User.Comments 層。製造データには出ない）
    C = pcbnew.Cmts_User
    rect(board, C, 5, 95, W - 5, L)
    text(board, C, 6, 113, "FRONT ZONE y 95-115: parts <= 4 mm (volume / switch / LED above)")
    rect(board, C, 42, 100, 58, L)
    text(board, C, 43, 101.5, "VOLUME", 1.0)
    rect(board, C, 78, 101, 86, L)
    text(board, C, 78.5, 102.5, "SWITCH", 1.0)
    rect(board, C, 17, 108, 23, L)
    text(board, C, 17.3, 109.5, "LED", 1.0)
    rect(board, C, 81, 0, W - 5, 15)
    text(board, C, 81.5, 13.5, "DC JACK: <= 3 mm", 1.0)
    rect(board, C, 30, 0, 93, 15)
    text(board, C, 31, 13.5, "SPEAKER TERMINALS above (~17 mm): <= 15 mm", 1.0)
    text(board, C, 20, -3, "REAR PANEL (top of screen)", 1.5)
    text(board, C, 0, L + 4, "FRONT PANEL", 1.5)
    for x, y, t, size in SILK:
        text(board, pcbnew.F_SilkS, x, y, t, size)

    # 配線
    r = Router(board, fps, netinfo)
    route(r)

    # ベタを塗り、GND のビアを打って、もう一度塗る
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    n = 0
    if "--no-stitch" not in sys.argv:
        n = stitch(board, r, [z for z in zones if z.GetNetname() == "GND"], fps)
        filler = pcbnew.ZONE_FILLER(board)
        filler.Fill(board.Zones())

    pcbnew.SaveBoard(PCB, board)
    print(f"saved {PCB}: {len(fps)} footprints, {len(nets)} nets, {len(board.GetTracks())} tracks/vias, GND stitch {n}")


if __name__ == "__main__":
    main()
