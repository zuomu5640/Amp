# 基板（amp.kicad_pcb）の外形と部品配置を生成するスクリプト。配線はしない（ユーザーが KiCad で引く）。
#
# 使い方（KiCad 付属の Python で。pcbnew モジュールを使う）:
#   "C:/Program Files/KiCad/10.0/bin/python.exe" -I -X utf8 gen_pcb.py
#   回路図 amp.kicad_sch から kicad-cli でネットリストを書き出し、部品・ネットはそれに従う。
#
# 座標は基板の左後ろの角を原点にした mm（x：前から見て左→右、y：後ろの端→前）。
# 配置の考え方は docs/pcb-layout.md。IC まわりは TI の評価基板 SLOU457 と同じ並べ方。
# ユーザーが KiCad で基板を編集し始めたら、以後はこのスクリプトで作り直さない（上書きになる）。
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

# ---------------------------------------------------------------- 配置表
# 参照番号: (x, y, 回転[度])。x, y はフットプリントの原点。回転は KiCad の向き（反時計回り）。
PLACE = {
    # --- A 入力（J4 → C1–C4、R1–R4）
    "J4": (11.5, 1.0, 270),   # 口が後ろ。先端が基板の端から 2.5mm 出て背面パネルの外の面とそろう
    "R1": (8.0, 21.6, 0), "R2": (14.2, 21.6, 0), "R3": (20.4, 21.6, 0), "R4": (26.6, 21.6, 0),
    "C1": (8.0, 27.0, 90), "C2": (14.2, 27.0, 90), "C3": (20.4, 27.0, 90), "C4": (26.6, 27.0, 90),
    # --- B 差動受け（L は U1 の左、R は右）
    "U1": (18.0, 45.5, 0),
    "R13": (10.8, 42.0, 0), "R12": (10.8, 43.8, 0), "R10": (10.8, 45.6, 0), "R11": (10.8, 47.4, 0),
    "C11": (21.5, 41.2, 0),   # U1 の 8 番のすぐ上
    "R17": (25.2, 43.6, 0), "R16": (25.2, 45.4, 0), "R14": (25.2, 47.2, 0), "R15": (25.2, 49.0, 0),
    "C5": (12.0, 59.5, 270), "C6": (24.0, 59.5, 270),
    # --- C 電源 RC・VREF
    "C10": (8.25, 70.0, 0), "C12": (20.25, 70.0, 0),
    "R20": (12.0, 78.6, 0), "R21": (23.0, 77.4, 0), "R22": (23.0, 80.6, 0),
    # --- LED・ボリュームのコネクタ
    "R30": (11.5, 84.0, 0), "J3": (8.2, 90.0, 0), "J5": (17.5, 90.0, 0),
    # --- U2 と左側（入力・制御）のピンの部品
    "U2": (43.0, 57.5, 0),    # 1 番ピンが左上（左後ろ）
    # 左側の部品は、U2 のピンにつながるパッドが右（IC 側）を向くように回す
    "R26": (35.3, 49.4, 0), "C24": (35.3, 51.0, 180), "C32": (35.3, 52.9, 0), "C33": (35.3, 55.0, 180),
    "C34": (35.3, 57.1, 180), "R31": (35.3, 59.0, 180), "C30": (35.3, 60.9, 0), "C31": (35.3, 63.0, 180),
    "R32": (35.3, 64.9, 180), "C35": (35.3, 66.5, 0),
    # --- U2 の右側。出力の線の通り道を先に決め、その脇に部品を置く（docs/pcb-layout.md の 5.2 節）
    #   回転は、つなぐ相手のパッドが通り道・ピンの側を向くように選んだ
    #   OUTPR（29 番）：右へ出てすぐ上へ（x 52.5–54）→ L3。OUTNL（21 番）：右へ出てすぐ下へ → L2
    #   OUTNR（27 番）・OUTPL（23 番）：真ん中を右へ（y 約 54・約 61）→ L4・L1
    "C41": (48.0, 50.1, 90), "C39": (46.4, 50.1, 90),                         # 31・32 番 PVCC（1nF が角に近い）
    "C46": (50.6, 51.0, 90), "C52": (50.6, 47.6, 90), "R42": (50.6, 43.9, 90),  # OUTPR：上へ行く線の左に縦 1 列
    "C47": (57.0, 55.6, 0), "C53": (60.0, 56.0, 270), "R43": (62.8, 56.5, 0),    # OUTNR：真ん中の 2 本の間
    "C44": (57.0, 59.4, 0), "C50": (60.0, 59.0, 90), "R40": (62.8, 58.5, 0),    # OUTPL：同上
    "C45": (50.6, 64.0, 270), "C51": (50.6, 67.4, 270), "R41": (50.6, 71.1, 270),  # OUTNL：下へ行く線の左に縦 1 列
    "C40": (48.0, 64.9, 270), "C38": (46.4, 64.9, 270),                         # 18・19 番 PVCC
    "C43": (44.8, 64.9, 270), "C42": (41.0, 65.6, 0),                          # 17 番 AVCC
    # --- 大容量（+ が外側）。真ん中の 2 本の出力はこの 2 個の間を右へ通る
    "C37": (60.4, 46.95, 270), "C36": (60.4, 68.05, 90),
    # --- インダクタ 2×2（評価基板と同じ、外側の列が少し内寄り）。パッド 1（IC 側）が内向き
    "L3": (62.0, 36.5, 90), "L4": (76.5, 38.8, 90),     # 後ろ：OUTPR・OUTNR
    "L2": (62.0, 78.5, 270), "L1": (76.5, 76.2, 270),   # 前：OUTNL・OUTPL
    # --- 出力フィルタとスピーカー線（R は後ろ、L は前）
    "C56": (58.5, 26.8, 0), "C60": (58.5, 24.6, 0), "R46": (58.5, 22.9, 0),
    "C57": (80.0, 28.8, 0), "C61": (80.0, 26.6, 0), "R47": (80.0, 24.9, 0),
    "J7": (66.9, 22.0, 0),
    "C55": (58.5, 88.2, 0), "C59": (58.5, 90.4, 0), "R45": (58.5, 92.1, 0),
    "C54": (80.0, 86.2, 0), "C58": (80.0, 88.4, 0), "R44": (80.0, 90.1, 0),
    "J6": (71.7, 92.0, 180),
    # --- 電源の入口（右端）
    "J1": (86.9, 20.0, 0), "F1": (89.3, 25.5, 270), "D1": (89.3, 53.0, 0), "J2": (86.9, 58.0, 0),
    # --- H ポップ音対策（前側の帯。高さ 4mm 以下の表面実装だけ）
    "U3": (34.0, 100.5, 0), "C20": (29.6, 102.0, 90), "C21": (29.6, 98.6, 90),
    "U4": (41.0, 100.5, 0), "C22": (38.4, 98.6, 90), "R24": (38.4, 102.6, 90),
    "C23": (41.0, 104.0, 0), "R23": (35.0, 105.6, 0), "R25": (44.0, 98.6, 90),
}

# シルクの参照番号の位置（既定の位置だとほかのシルクやパッドに重なるもの）
REF_AT = {"J4": (19.5, 10.0), "C37": (67.0, 52.0), "C36": (67.0, 63.0)}

# 線幅の決まり（net class）。ラベルのないネットは KiCad が自動で名前を付ける（Net-(U2-OUTPR) など）ので、
# そのネットに含まれるピンで指定し、実際のネット名に合わせたパターンを書き込む
NETCLASSES = [
    # 名前, 線幅, クリアランス, ビア径, ビア穴, ピン。クリアランスは IC のピンの間（0.25mm）に合わせて 0.2mm
    ("Power", 2.0, 0.2, 0.8, 0.4, ["J1:1", "F1:2", "J2:2"]),                     # 入口〜ヒューズ〜スイッチ〜+24V
    ("Output", 1.5, 0.2, 0.8, 0.4, ["U2:21", "U2:23", "U2:27", "U2:29",          # IC の出力〜インダクタ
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
def P(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y))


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
    s.SetWidth(pcbnew.FromMM(width))
    board.Add(s)


def text(board, layer, x, y, t, size=1.2):
    s = pcbnew.PCB_TEXT(board)
    s.SetText(t)
    s.SetPosition(P(x, y))
    s.SetLayer(layer)
    s.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size)))
    s.SetTextThickness(pcbnew.FromMM(size * 0.15))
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
    tb.SetComment(0, "外形と部品配置は gen_pcb.py で生成。配線はユーザーが行う")
    tb.SetComment(1, "原点＝基板の左後ろの角。x：前から見て左→右、y：後ろ→前")

    # 製造の決まり（JLCPCB の 2 層基板の能力より余裕をとる）
    ds = board.GetDesignSettings()
    mm = pcbnew.FromMM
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
    gnd = netinfo["GND"]
    for la in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = polygon_zone(board, box(2.5, 0.5, W - 2.5, L - 0.5), [la], net=gnd)
        z.SetZoneName("GND")
        z.SetLocalClearance(mm(0.3))
        z.SetMinThickness(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)

    # 禁止領域：左右 2.5mm は銅箔なし、左右 5mm は部品なし
    for x0, x1 in ((0, 2.5), (W - 2.5, W)):
        z = polygon_zone(board, box(x0, 0, x1, L), [pcbnew.F_Cu, pcbnew.B_Cu], rule=True)
        z.SetZoneName("溝・銅箔なし")
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowPads(True)
        z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowFootprints(False)
    for x0, x1 in ((0, 5), (W - 5, W)):
        z = polygon_zone(board, box(x0, 0, x1, L), [pcbnew.F_Cu, pcbnew.B_Cu], rule=True)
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

    pcbnew.SaveBoard(PCB, board)
    print(f"saved {PCB}: {len(fps)} footprints, {len(nets)} nets")


if __name__ == "__main__":
    main()
