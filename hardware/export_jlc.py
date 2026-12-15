"""JLCPCB に上げるファイルを amp.kicad_pcb から作る。

出力（hardware/jlcpcb/）：
  amp_gerbers.zip  ガーバー（銅箔・レジスト・ペースト・シルク・外形）とドリル
  amp_bom_jlc.csv  BOM（Comment, Designator, Footprint, LCSC）
  amp_cpl_jlc.csv  部品位置（Designator, Mid X, Mid Y, Layer, Rotation）

- 部品位置は kicad-cli の出力をそのまま使う（ガーバーと同じ絶対座標。回転は KiCad の値のまま）。
  JLCPCB 側の回転の補正は、発注画面のプレビューで確かめる（docs/order-check.md）。
- 「部品配置データに含めない」の部品（手はんだ）は、BOM・部品位置の両方に入れない。
- LCSC 番号のない表面実装部品があれば止める。

使い方：hardware/ で "C:/Program Files/KiCad/10.0/bin/python.exe" -I -X utf8 export_jlc.py
  （pcbnew を使うので KiCad 付属の Python で。KICAD_CLI で kicad-cli の場所を変えられる）
"""
import csv
import collections
import os
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "amp.kicad_pcb")
OUT = os.path.join(HERE, "jlcpcb")
CLI = os.environ.get("KICAD_CLI", "C:/Program Files/KiCad/10.0/bin/kicad-cli.exe")


def run(*args):
    subprocess.run([CLI, *args], check=True, stdout=subprocess.DEVNULL)


def main():
    os.makedirs(OUT, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        g = os.path.join(tmp, "gerber")
        os.makedirs(g)
        run("pcb", "export", "gerbers", "--board-plot-params", "-o", g, PCB)
        run("pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th", "-o", g + os.sep, PCB)
        with zipfile.ZipFile(os.path.join(OUT, "amp_gerbers.zip"), "w", zipfile.ZIP_DEFLATED) as z:
            for name in sorted(os.listdir(g)):
                z.write(os.path.join(g, name), name)

        pos = os.path.join(tmp, "pos.csv")
        run("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "--exclude-dnp", "-o", pos, PCB)

        with open(pos, encoding="utf-8") as f:
            placed = list(csv.DictReader(f))

    import pcbnew  # KiCad 付属の Python で動かす
    info = {}
    for fp in pcbnew.LoadBoard(PCB).GetFootprints():
        fields = {x.GetName(): x.GetText() for x in fp.GetFields()}
        info[fp.GetReference()] = {"Value": fp.GetValue(), "Footprint": fp.GetFPID().GetLibItemName().wx_str(),
                                   "LCSC": fields.get("LCSC", "")}

    refs = {r["Ref"] for r in placed}
    bad = [r for r in placed if r["Side"] != "top"]
    if bad:
        sys.exit("裏面の部品がある: " + ", ".join(r["Ref"] for r in bad))
    missing = sorted(r for r in refs if not info.get(r, {}).get("LCSC"))
    if missing:
        sys.exit("LCSC 番号のない実装部品がある: " + ", ".join(missing))

    with open(os.path.join(OUT, "amp_cpl_jlc.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for r in placed:
            w.writerow([r["Ref"], r["PosX"] + "mm", r["PosY"] + "mm", "Top", r["Rot"]])

    groups = collections.OrderedDict()
    for ref in sorted(refs, key=lambda s: (s.rstrip("0123456789"), int(s.lstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ")))):
        r = info[ref]
        groups.setdefault((r["Value"], r["Footprint"], r["LCSC"]), []).append(ref)
    with open(os.path.join(OUT, "amp_bom_jlc.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC"])
        for (val, fp, lcsc), rs in groups.items():
            w.writerow([val, ",".join(rs), fp, lcsc])

    print(f"部品 {len(refs)} 個、{len(groups)} 行（LCSC {len({k[2] for k in groups})} 品種）→ {OUT}")


if __name__ == "__main__":
    main()
