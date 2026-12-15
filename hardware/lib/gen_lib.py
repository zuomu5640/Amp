# KiCad 10 ライブラリ生成スクリプト（アンプ基板用）
# 出力: <repo>/hardware/lib/amp.kicad_sym, <repo>/hardware/lib/amp.pretty/*.kicad_mod
import re, os, sys, io

KI = os.environ.get("KICAD_SHARE", "C:/Program Files/KiCad/10.0/share/kicad")  # クラウドでは Docker イメージの /usr/share/kicad
OUT = sys.argv[1]  # repo/hardware/lib
os.makedirs(OUT + "/amp.pretty", exist_ok=True)

def q(s):
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'

# ---------------------------------------------------------------- symbols
def stock_block(lib, name):
    s = open(f"{KI}/symbols/{lib}.kicad_sym", encoding="utf-8").read()
    i = s.find(f'\n\t(symbol "{name}"')
    j = s.find('\n\t(symbol "', i + 10)
    if j < 0:
        j = s.rfind('\n)')
    return s[i:j].rstrip() + "\n"

def renamed(lib, name, new):
    b = stock_block(lib, name)
    b = b.replace(f'(symbol "{name}"', f'(symbol "{new}"')
    b = b.replace(f'(symbol "{name}_', f'(symbol "{new}_')
    BASES[new] = b
    return b

def prop(name, val, at=(0, 0, 0), hide=True, justify=None):
    j = f"\n\t\t\t\t(justify {justify})" if justify else ""
    h = "\n\t\t\t(hide yes)" if hide else ""
    return (f'\t\t(property {q(name)} {q(val)}\n\t\t\t(at {at[0]} {at[1]} {at[2]})\n'
            f'\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no){h}\n'
            f'\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t){j}\n\t\t\t)\n\t\t)\n')

BASES = {}

def base_field(base, key):
    """元シンボルの Reference / Value の位置と寄せ方をそのまま使う（違うと回路図で lib_symbol_mismatch になる）"""
    m = re.search(r'\(property "%s" "[^"]*"\n\t\t\t\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)(.*?)\n\t\t\)\n' % key, BASES[base], re.S)
    j = re.search(r'\(justify ([^)]+)\)', m.group(4))
    return (m.group(1), m.group(2), m.group(3)), (j.group(1) if j else None)

def derived(name, base, ref, value, fp, lcsc, mpn, mfr, desc, ds="", kw="", refat=None, valat=None):
    s = f'\t(symbol {q(name)}\n\t\t(extends {q(base)})\n'
    (ra, rj), (va, vj) = base_field(base, "Reference"), base_field(base, "Value")
    s += prop("Reference", ref, ra, hide=False, justify=rj)
    s += prop("Value", value, va, hide=False, justify=vj)
    s += prop("Footprint", fp)
    s += prop("Datasheet", ds)
    s += prop("Description", desc)
    s += prop("LCSC", lcsc)
    s += prop("MPN", mpn)
    s += prop("Manufacturer", mfr)
    if kw:
        s += prop("ki_keywords", kw)
    s += "\t\t(embedded_fonts no)\n\t)\n"
    return s

def pin(etype, x, y, rot, name, num, length=2.54, hidden=False):
    h = "\n\t\t\t\t(hide yes)" if hidden else ""
    return (f'\t\t\t(pin {etype} line\n\t\t\t\t(at {x} {y} {rot})\n\t\t\t\t(length {length}){h}\n'
            f'\t\t\t\t(name {q(name)}\n\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n\t\t\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)\n'
            f'\t\t\t\t(number {q(num)}\n\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n\t\t\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)\n\t\t\t)\n')

def rect(x0, y0, x1, y1):
    return (f'\t\t\t(rectangle\n\t\t\t\t(start {x0} {y0})\n\t\t\t\t(end {x1} {y1})\n'
            f'\t\t\t\t(stroke\n\t\t\t\t\t(width 0.254)\n\t\t\t\t\t(type default)\n\t\t\t\t)\n'
            f'\t\t\t\t(fill\n\t\t\t\t\t(type background)\n\t\t\t\t)\n\t\t\t)\n')

def ic(name, ref, value, fp, lcsc, mpn, mfr, desc, ds, kw, left, right, bottom, top=(), w=20.32, pos=True):
    """left/right/top/bottom: list of (etype, name, num) or None for gap."""
    pitch = 2.54
    n = max(len(left), len(right)) + (2 if bottom else 0)
    h = (n + 1) * pitch
    top_y = round(h / 2 / pitch) * pitch
    bot_y = top_y - (n + 1) * pitch
    hw = w / 2
    s = (f'\t(symbol {q(name)}\n\t\t(pin_names\n\t\t\t(offset 1.016)\n\t\t)\n\t\t(exclude_from_sim no)\n'
         f'\t\t(in_bom yes)\n\t\t(on_board yes)\n\t\t(in_pos_files {"yes" if pos else "no"})\n\t\t(duplicate_pin_numbers_are_jumpers no)\n')
    s += prop("Reference", ref, (-hw, top_y + 1.27, 0), hide=False, justify="left")
    s += prop("Value", value, (-hw, round(bot_y - (7.62 if bottom else 1.27), 2), 0), hide=False, justify="left")
    s += prop("Footprint", fp)
    s += prop("Datasheet", ds)
    s += prop("Description", desc)
    s += prop("LCSC", lcsc)
    s += prop("MPN", mpn)
    s += prop("Manufacturer", mfr)
    s += prop("ki_keywords", kw)
    s += f'\t\t(symbol "{name}_0_1"\n' + rect(-hw, top_y, hw, bot_y) + '\t\t)\n'
    s += f'\t\t(symbol "{name}_1_1"\n'
    for i, p in enumerate(left):
        if p: s += pin(p[0], -hw - 5.08, round(top_y - (i + 1) * pitch, 2), 0, p[1], p[2], 5.08)
    for i, p in enumerate(right):
        if p: s += pin(p[0], hw + 5.08, round(top_y - (i + 1) * pitch, 2), 180, p[1], p[2], 5.08)
    nb = len(bottom)
    for i, p in enumerate(bottom):
        if p: s += pin(p[0], round((i - (nb - 1) / 2) * pitch, 2), round(bot_y - 5.08, 2), 90, p[1], p[2], 5.08)
    nt = len(top)
    for i, p in enumerate(top):
        if p: s += pin(p[0], round((i - (nt - 1) / 2) * pitch, 2), round(top_y + 5.08, 2), 270, p[1], p[2], 5.08)
    s += '\t\t)\n\t\t(embedded_fonts no)\n\t)\n'
    return s

syms = []
# ベース（標準ライブラリから複製して改名）
syms.append(renamed("Device", "R", "Base_R"))
syms.append(renamed("Device", "C", "Base_C"))
syms.append(renamed("Device", "C_Polarized", "Base_C_Polarized"))
syms.append(renamed("Device", "L", "Base_L"))
syms.append(renamed("Device", "D_Schottky", "Base_D_Schottky"))
# 手はんだ部品は JLCPCB の部品配置データ（CPL）に載せない
syms.append(renamed("Device", "C_Polarized", "Base_C_Polarized_HandSolder").replace("(in_pos_files yes)", "(in_pos_files no)"))
syms.append(renamed("Device", "Fuse", "Base_Fuse_HandSolder").replace("(in_pos_files yes)", "(in_pos_files no)"))
syms.append(renamed("Amplifier_Operational", "LM2904", "Base_OpAmp_Dual"))

FP_R = {"0603": "Resistor_SMD:R_0603_1608Metric", "0805": "Resistor_SMD:R_0805_2012Metric", "1206": "Resistor_SMD:R_1206_3216Metric", "2512": "Resistor_SMD:R_2512_6332Metric"}
FP_C = {"0603": "Capacitor_SMD:C_0603_1608Metric", "0805": "Capacitor_SMD:C_0805_2012Metric", "1206": "Capacitor_SMD:C_1206_3216Metric", "1210": "Capacitor_SMD:C_1210_3225Metric"}

# (symbol name, value, package, LCSC, MPN, maker, description)
RES = [
    ("R_3R3_0603", "3.3", "0603", "C22979", "0603WAF330KT5E", "UNI-ROYAL", "3.3Ω ±1% 100mW 0603（出力 RC）"),
    ("R_10R_0805", "10", "0805", "C96347", "RC0805FR-0710RL", "YAGEO", "10Ω ±1% 125mW 0805（スナバ）"),
    ("R_100R_2512", "100", "2512", "C35218", "25121WF1000T4E", "UNI-ROYAL", "100Ω ±1% 1W 2512（オペアンプ電源 RC。電源投入時の 220µF 充電パルスに耐えるため 2512）"),
    ("R_4k7_0603", "4.7k", "0603", "C23162", "0603WAF4701T5E", "UNI-ROYAL", "4.7kΩ ±1% 0603（SYNC）"),
    ("R_5k6_0603", "5.6k", "0603", "C23189", "0603WAF5601T5E", "UNI-ROYAL", "5.6kΩ ±1% 0603（GAIN 20dB）"),
    ("R_10k_0603", "10k", "0603", "C25804", "0603WAF1002T5E", "UNI-ROYAL", "10kΩ ±1% 0603"),
    ("R_22k_0603", "22k", "0603", "C31850", "0603WAF2202T5E", "UNI-ROYAL", "22kΩ ±1% 0603（SDZ_DRV 引き上げ）"),
    ("R_100k_0603", "100k", "0603", "C25803", "0603WAF1003T5E", "UNI-ROYAL", "100kΩ ±1% 0603（入力ブリーダ）"),
    ("R_510k_0603", "510k", "0603", "C23192", "0603WAF5103T5E", "UNI-ROYAL", "510kΩ ±1% 0603（SENSE 分圧 上、しきい値 約21V）"),
    ("R_1k_1206", "1k", "1206", "C4410", "1206W4F1001T5E", "UNI-ROYAL", "1kΩ ±1% 250mW 1206（Vref 分圧。約 0.12W）"),
    ("R_10k_1206", "10k", "1206", "C17902", "1206W4F1002T5E", "UNI-ROYAL", "10kΩ ±1% 250mW 1206（LED）"),
    ("R_10k_0.1%_0603", "10k 0.1%", "0603", "C95204", "RT0603BRD0710KL", "YAGEO", "10kΩ ±0.1% 25ppm 薄膜 0603（差動受け Rin）"),
    ("R_3k_0.1%_0603", "3k 0.1%", "0603", "C860379", "RT0603BRB073KL", "YAGEO", "3kΩ ±0.1% 10ppm 薄膜 0603（差動受け Rf）"),
]
CAP = [
    ("C_47p_0603", "47p C0G", "0603", "C1671", "CL10C470JB8NNNC", "Samsung", "47pF 50V C0G 0603（SYNC）"),
    ("C_330p_0603", "330p C0G", "0603", "C1664", "CL10C331JB8NNNC", "Samsung", "330pF 50V C0G 0603（スナバ）"),
    ("C_1n_0603", "1n C0G", "0603", "C163508", "CL10C102JB8NNNC", "Samsung", "1nF 50V C0G 0603（PVCC）"),
    ("C_10n_0603", "10n", "0603", "C57112", "0603B103K500NT", "FH", "10nF 50V X7R 0603（出力 RC）"),
    ("C_100n_0603", "100n", "0603", "C14663", "CC0603KRX7R9BB104", "YAGEO", "100nF 50V X7R 0603"),
    ("C_220n_0603", "220n", "0603", "C64705", "CL10B224KB8NNNC", "Samsung", "220nF 50V X7R 0603（ブートストラップ）"),
    ("C_330n_25V_0603", "330n 25V", "0603", "C1615", "0603B334K250NT", "FH", "330nF 25V X7R 0603（TPS3808 CT）"),
    ("C_1u_0603", "1u X5R", "0603", "C15849", "CL10A105KB8NNNC", "Samsung", "1µF 50V X5R 0603"),
    ("C_1u_0805", "1u X7R", "0805", "C91185", "CC0805KKX7R9BB105", "YAGEO", "1µF 50V X7R 0805（GVDD・入力 AC 結合）"),
    ("C_680n_1206", "680n", "1206", "C145012", "CC1206KKX7R9BB684", "YAGEO", "0.68µF 50V X7R 1206（出力フィルタ）"),
    ("C_10u_1210", "10u", "1210", "C2918502", "CS3225X7R106K500NRL", "Samwha", "10µF 50V X7R 1210（AVCC）"),
]
for n, v, pk, lc, mpn, mfr, d in RES:
    syms.append(derived(n, "Base_R", "R", v, FP_R[pk], lc, mpn, mfr, d, kw="R res resistor"))
for n, v, pk, lc, mpn, mfr, d in CAP:
    syms.append(derived(n, "Base_C", "C", v, FP_C[pk], lc, mpn, mfr, d, kw="C cap capacitor"))
syms.append(derived("CP_22u_35V_SMD", "Base_C_Polarized", "C", "22u 35V", "Capacitor_SMD:CP_Elec_5x5.8", "C336199",
                    "EEE-FK1V220R", "Panasonic", "22µF 35V 電解 表面実装 φ5×5.8（直流カット・Vref）", kw="CP cap electrolytic"))
syms.append(derived("CP_220u_35V_THT", "Base_C_Polarized_HandSolder", "C", "220u 35V", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", "",
                    "35ZLH220MEFC8X11.5", "Rubycon", "220µF 35V 105℃ 低ESR φ8×11.5 リード（手はんだ、秋月 102718）", kw="CP cap electrolytic"))
syms.append(derived("L_10u_SRP1265A", "Base_L", "L", "10u", "amp:L_Bourns_SRP1265A", "C840531", "SRP1265A-100M", "Bourns",
                    "10µH 10A 16.5mΩ シールド 13.5×12.5mm（出力フィルタ）", kw="L inductor", refat=(-1.27, 0, 90), valat=(1.905, 0, 90)))
syms.append(derived("D_SS54", "Base_D_Schottky", "D", "SS54", "Diode_SMD:D_SMA", "C22452", "SS54", "MDD",
                    "ショットキー 40V 5A SMA（逆接続保護）", kw="diode schottky", refat=(0, 2.54, 0), valat=(0, -2.54, 0)))
syms.append(derived("F_MF-563_T4A", "Base_Fuse_HandSolder", "F", "T4A", "amp:Fuseholder_5x20mm_Marushin_MF-563", "",
                    "MF-563 + 0034.3123", "Marushin / SCHURTER", "ヒューズホルダー MF-563（秋月 114929）＋ T4A 5×20mm タイムラグ（手はんだ）", kw="fuse"))
syms.append(derived("NE5532DR", "Base_OpAmp_Dual", "U", "NE5532", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "C7426", "NE5532DR", "Texas Instruments",
                    "デュアル低雑音オペアンプ SOIC-8（差動受け）", ds="https://www.ti.com/lit/ds/symlink/ne5532.pdf", kw="dual opamp",
                    refat=(0, 5.08, 0), valat=(0, -5.08, 0)))
# 78L05 は派生にすると回路図で lib_symbol_mismatch の警告が出たため、標準の MC78L05_SOT89 を丸ごと複製して値を書き換える
def full_copy(lib, name, new, vals, extra):
    b = renamed(lib, name, new)
    for k, v in vals.items():
        b, n = re.subn(r'(\(property "%s" )"[^"]*"' % k, lambda m: m.group(1) + q(v), b)
        assert n == 1, k
    i = b.find('\t\t(symbol "')
    return b[:i] + "".join(prop(k, v) for k, v in extra.items()) + b[i:]
syms.append(full_copy("Regulator_Linear", "MC78L05_SOT89", "78L05_SOT89",
                      {"Value": "78L05", "Datasheet": "https://www.unisonic.com.tw/datasheet/78LXX.pdf",
                       "Description": "5V 100mA レギュレータ SOT-89（1=OUT 2=GND 3=IN）。UTC 78L05G-AB3-R"},
                      {"LCSC": "C71136", "MPN": "78L05G-AB3-R", "Manufacturer": "UTC"}))

# TPA3128D2
# 回路図で線を素直に引けるように、ピンを機能ごとに並べる（番号は実物どおり）
# 左：制御 → 入力（4 行おき）→ ゲイン・GVDD・SYNC → GND に落とす設定ピン。右：出力 4 系統（BS の 3 行下に OUT、10 行おき）。上：電源
def rows(n, d):
    r = [None] * n
    for k, v in d.items(): r[k] = v
    return r
L = rows(41, {3: ("input", "~{SDZ}", "2"), 4: ("open_collector", "~{FAULTZ}", "3"),
              7: ("input", "LINP", "10"), 11: ("input", "LINN", "11"), 15: ("input", "RINP", "4"), 19: ("input", "RINN", "5"),
              23: ("input", "GAIN/SLV", "8"), 27: ("input", "PLIMIT", "6"), 28: ("power_out", "GVDD", "7"), 32: ("bidirectional", "SYNC", "16"),
              36: ("input", "MUTE", "12"), 37: ("input", "MODSEL", "1"), 38: ("input", "AM0", "15"), 39: ("input", "AM1", "14"), 40: ("input", "AM2", "13")})
R = rows(41, {4: ("passive", "BSPL", "24"), 7: ("output", "OUTPL", "23"), 14: ("passive", "BSNL", "20"), 17: ("output", "OUTNL", "21"),
              24: ("passive", "BSPR", "30"), 27: ("output", "OUTPR", "29"), 34: ("passive", "BSNR", "26"), 37: ("output", "OUTNR", "27")})
T = [("power_in", "PVCC", "18"), ("power_in", "PVCC", "19"), ("power_in", "PVCC", "31"), ("power_in", "PVCC", "32"), ("power_in", "AVCC", "17")]
B = [("power_in", "GND", "9"), ("power_in", "GND", "22"), ("power_in", "GND", "25"), ("power_in", "GND", "28"), ("passive", "EP", "33")]
syms.append(ic("TPA3128D2DAP", "U", "TPA3128D2", "Package_SO:HTSSOP-32-1EP_6.1x11mm_P0.65mm_EP5.2x11mm_Mask4.11x4.36mm_ThermalVias",
               "C473362", "TPA3128D2DAPR", "Texas Instruments", "2×30W D級アンプ HTSSOP-32 PowerPAD（EP=33 は GND へ）",
               "https://www.ti.com/lit/ds/symlink/tpa3128d2.pdf", "class-D amplifier", L, R, B, top=T, w=25.4))
# TPS3808 DRV (WSON-6) — ピン番号は SOT-23 版と違う
L = [("power_in", "VDD", "1"), ("input", "SENSE", "2"), ("passive", "CT", "3"), ("input", "~{MR}", "4")]
R = [("open_collector", "~{RESET}", "6"), None, None, None]
B = [("power_in", "GND", "5"), ("passive", "EP", "7")]
syms.append(ic("TPS3808G01DRV", "U", "TPS3808G01", "amp:WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm_TI_DRV0006A",
               "C477447", "TPS3808G01DRVR", "Texas Instruments", "電圧監視リセット IC 可変しきい値 WSON-6（1=VDD 2=SENSE 3=CT 4=MR 5=GND 6=RESET 7=EP）",
               "https://www.ti.com/lit/ds/symlink/tps3808.pdf", "supervisor reset", L, R, B, w=12.7))
# 4.4mm ジャック
L = [("passive", "T/L+", "T"), ("passive", "R1/L-", "R1"), ("passive", "R2/R+", "R2"), ("passive", "R3/R-", "R3"), ("passive", "S/GND", "S"), None,
     ("passive", "B/SW", "B"), ("passive", "TC/SW", "TC")]
syms.append(ic("Jack_4.4mm_NBA1-24-001", "J", "NBA1-24-001", "amp:Jack_4.4mm_NipponDics_NBA1-24-001", "",
               "NBA1-24-001", "日本ディックス", "4.4mm 5極バランスジャック 基板取付 L型 検出スイッチ付き（秋月 130256、手はんだ）。JEITA RC-8141C: T=L+ R1=L- R2=R+ R3=R- S=GND。B-TC は挿入検出スイッチ",
               "https://akizukidenshi.com/goodsaffix/NBA1-24-001.pdf", "audio jack 4.4mm balanced pentaconn", [], L, [], w=10.16, pos=False))

lib = "(kicad_symbol_lib\n\t(version 20251024)\n\t(generator \"amp_lib_gen\")\n\t(generator_version \"10.0\")\n" + "".join(syms) + ")\n"
io.open(OUT + "/amp.kicad_sym", "w", encoding="utf-8", newline="\n").write(lib)

# ---------------------------------------------------------------- footprints
def fp_header(name, descr, tags, attr, ref_y, val_y):
    return (f'(footprint {q(name)}\n\t(version 20260206)\n\t(generator "amp_lib_gen")\n\t(layer "F.Cu")\n'
            f'\t(descr {q(descr)})\n\t(tags {q(tags)})\n'
            f'\t(property "Reference" "REF**"\n\t\t(at 0 {ref_y} 0)\n\t\t(layer "F.SilkS")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1 1)\n\t\t\t\t(thickness 0.15)\n\t\t\t)\n\t\t)\n\t)\n'
            f'\t(property "Value" {q(name)}\n\t\t(at 0 {val_y} 0)\n\t\t(layer "F.Fab")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1 1)\n\t\t\t\t(thickness 0.15)\n\t\t\t)\n\t\t)\n\t)\n'
            f'\t(attr {attr})\n\t(duplicate_pad_numbers_are_jumpers no)\n')

def line(x0, y0, x1, y1, layer, w):
    return (f'\t(fp_line\n\t\t(start {x0:g} {y0:g})\n\t\t(end {x1:g} {y1:g})\n\t\t(stroke\n\t\t\t(width {w})\n\t\t\t(type solid)\n\t\t)\n\t\t(layer {q(layer)})\n\t)\n')

def box(x0, y0, x1, y1, layer, w):
    return line(x0, y0, x1, y0, layer, w) + line(x1, y0, x1, y1, layer, w) + line(x1, y1, x0, y1, layer, w) + line(x0, y1, x0, y0, layer, w)

def circle(cx, cy, r, layer, w):
    return (f'\t(fp_circle\n\t\t(center {cx:g} {cy:g})\n\t\t(end {cx + r:g} {cy:g})\n\t\t(stroke\n\t\t\t(width {w})\n\t\t\t(type solid)\n\t\t)\n\t\t(fill no)\n\t\t(layer {q(layer)})\n\t)\n')

def text_fab(y):
    return (f'\t(fp_text user "${{REFERENCE}}"\n\t\t(at 0 {y} 0)\n\t\t(layer "F.Fab")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1 1)\n\t\t\t\t(thickness 0.15)\n\t\t\t)\n\t\t)\n\t)\n')

def smd(num, x, y, w, h, shape="roundrect", layers='"F.Cu" "F.Mask" "F.Paste"'):
    rr = "\n\t\t(roundrect_rratio 0.25)" if shape == "roundrect" else ""
    return f'\t(pad {q(num)} smd {shape}\n\t\t(at {x:g} {y:g})\n\t\t(size {w:g} {h:g})\n\t\t(layers {layers}){rr}\n\t)\n'

def tht(num, x, y, w, h, dx, dy=None, shape="oval"):
    drill = f"(drill oval {dx:g} {dy:g})" if dy is not None else f"(drill {dx:g})"
    return (f'\t(pad {q(num)} thru_hole {shape}\n\t\t(at {x:g} {y:g})\n\t\t(size {w:g} {h:g})\n\t\t{drill}\n'
            f'\t\t(layers "*.Cu" "*.Mask")\n\t\t(remove_unused_layers no)\n\t)\n')

def save(name, body):
    io.open(f"{OUT}/amp.pretty/{name}.kicad_mod", "w", encoding="utf-8", newline="\n").write(body + "\t(embedded_fonts no)\n)\n")

# 1) Bourns SRP1265A: 推奨レイアウト 外側 14.2 / 内側 8.0 / パッド高さ 5.0 → パッド 3.1×5.0、中心 ±5.55
n = "L_Bourns_SRP1265A"
b = fp_header(n, "Bourns SRP1265A シールドパワーインダクタ 13.5×12.5×6.2mm。推奨レイアウト（外側 14.2、内側 8.0、パッド高さ 5.0）どおり。https://www.bourns.com/docs/Product-Datasheets/SRP1265A.pdf",
              "inductor Bourns SRP1265A", "smd", -7.6, 7.6)
b += box(-6.75, -6.25, 6.75, 6.25, "F.Fab", 0.1)
b += box(-7.35, -6.5, 7.35, 6.5, "F.CrtYd", 0.05)
b += line(-6.86, -6.36, 6.86, -6.36, "F.SilkS", 0.12) + line(-6.86, 6.36, 6.86, 6.36, "F.SilkS", 0.12)
b += text_fab(0)
b += smd("1", -5.55, 0, 3.1, 5.0) + smd("2", 5.55, 0, 3.1, 5.0)
save(n, b)

# 2) TPS3808 DRV0006A: TI ランドパターン（パッド 0.45×0.3、中心 X ±0.975、ピッチ 0.65、EP 1.0×1.6）
n = "WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm_TI_DRV0006A"
src = open(f"{KI}/footprints/Package_SON.pretty/WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm.kicad_mod", encoding="utf-8").read()
src = src.replace('(footprint "WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm"', f'(footprint "{n}"')
src = src.replace('(property "Value" "WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm"', f'(property "Value" "{n}"')
src = re.sub(r'\(descr "[^"]*"\)', '(descr "TI DRV0006A WSON-6 2×2mm。端子パッドを TI の LAND PATTERN EXAMPLE（0.45×0.3、中心間 1.95）に合わせた。TPS3808 データシート SBVS050N p.34")', src)
for num, x, y in [("1", -0.975, -0.65), ("2", -0.975, 0), ("3", -0.975, 0.65), ("4", 0.975, 0.65), ("5", 0.975, 0), ("6", 0.975, -0.65)]:
    src, k = re.subn(r'\(pad "%s" smd roundrect\n\t\t\(at [^)]*\)\n\t\t\(size [^)]*\)' % num,
                     f'(pad "{num}" smd roundrect\n\t\t(at {x} {y})\n\t\t(size 0.45 0.3)', src)
    assert k == 1, num
# EP のペースト：TI EXAMPLE STENCIL DESIGN（p.35）1.0×0.7 を Y=±0.45 に 2 個
for yy in ("-0.4", "0.4"):
    src, k = re.subn(r'\(pad "" smd roundrect\n\t\t\(at 0 %s\)\n\t\t\(size 0.81 0.64\)' % yy,
                     '(pad "" smd roundrect\n\t\t(at 0 %s)\n\t\t(size 1 0.7)' % ("-0.45" if yy[0] == "-" else "0.45"), src)
    assert k == 1, yy
io.open(f"{OUT}/amp.pretty/{n}.kicad_mod", "w", encoding="utf-8", newline="\n").write(src)

# 3) 日本ディックス NBA1-24-001（4.4mm 5極、基板取付）。参考基板孔寸法（t1.6）より
#    原点 = 基準面（端子位置の基準）とジャック中心線の交点。X+ が奥。ジャック先端は基準面から X=-3.5 まで出る
n = "Jack_4.4mm_NipponDics_NBA1-24-001"
b = fp_header(n, "日本ディックス NBA1-24-001 4.4mm 5極ジャック（基板取付、L型、検出SW付き）。メーカー図面『参考基板孔寸法(t1.6)』どおり：長穴 1.4×0.7(+0.1)。原点は基準面。ジャック先端は X=-3.5（パネル面に合わせる）",
              "audio jack 4.4mm balanced NBA1-24-001", "through_hole", -6.0, 6.0)
b += box(-3.5, -3.45, 0, 3.45, "F.Fab", 0.1)      # 先端の筒（φ6.5 → 図面 6.9 幅）
b += box(0, -4.25, 18.7, 4.25, "F.Fab", 0.1)      # 本体 18.7×8.5
b += line(-3.5, 0, 18.7, 0, "F.Fab", 0.05)
b += box(-3.75, -5.65, 19.2, 5.65, "F.CrtYd", 0.05)
b += line(0, -5.35, 18.81, -5.35, "F.SilkS", 0.12) + line(0, 5.35, 18.81, 5.35, "F.SilkS", 0.12)  # パッド外端 ±5.1 の外
b += line(-3.5, -4.6, -3.5, 4.6, "Dwgs.User", 0.1)
b += (f'\t(fp_text user "パネル面"\n\t\t(at -3.5 -5.8 0)\n\t\t(layer "Dwgs.User")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 0.6 0.6)\n\t\t\t\t(thickness 0.1)\n\t\t\t)\n\t\t)\n\t)\n')
b += text_fab(0)
SL = dict(w=2.35, h=1.7, dx=1.5, dy=0.8)  # パッド＝メーカー図面の「はんだ用エリア」2.35×1.7（T は 1.7×2.4）。長穴 1.5×0.8（図面 1.4×0.7+0.1 の上限）
for num, x in [("S", 1.6), ("R3", 4.3), ("R2", 7.0), ("R1", 9.7)]:
    for y in (-3.45, 3.45):
        b += tht(num, x, y, SL["w"], SL["h"], SL["dx"], SL["dy"])
b += tht("B", 13.75, -4.25, SL["w"], SL["h"], SL["dx"], SL["dy"])
b += tht("TC", 13.75, 4.25, SL["w"], SL["h"], SL["dx"], SL["dy"])
for y in (-2.4, 2.4):
    b += tht("T", 17.5, y, 1.7, 2.4, SL["dy"], SL["dx"])   # 縦向きの長穴、はんだ用エリア 1.7×2.4
save(n, b)

# 4) マル信 MF-563 ヒューズホルダー（5×20mm、基板取付）。端子 幅1.2×厚0.4、ピッチ 21.8(+0.4)、本体 24.2×9.5
n = "Fuseholder_5x20mm_Marushin_MF-563"
b = fp_header(n, "マル信無線電機 MF-563 基板取付ヒューズホルダー 5×20mm（秋月 114929）。端子 1.2×0.4mm、ピッチ 21.8mm、本体 24.2×9.5mm、キャップ 26×9.5mm",
              "fuse holder 5x20 MF-563", "through_hole", -6.0, 6.0)
b += box(-1.2, -4.75, 23.0, 4.75, "F.Fab", 0.1)   # 本体（ピン1 から -1.2、ピン2 から +1.2）
b += box(-2.1, -4.75, 23.9, 4.75, "Dwgs.User", 0.1)  # キャップ 26mm
b += box(-2.35, -5.0, 24.15, 5.0, "F.CrtYd", 0.05)
b += line(-1.31, -4.86, 23.11, -4.86, "F.SilkS", 0.12) + line(-1.31, 4.86, 23.11, 4.86, "F.SilkS", 0.12)
b += text_fab(0)
b += tht("1", 0, 0, 2.6, 2.6, 1.5, shape="circle") + tht("2", 21.8, 0, 2.6, 2.6, 1.5, shape="circle")
save(n, b)
print("ok")
