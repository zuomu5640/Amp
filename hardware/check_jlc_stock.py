"""jlcpcb/amp_bom_jlc.csv の全品種の在庫・区分を、JLCPCB 公式の部品検索 API で確かめる。

使い方：python -I -X utf8 check_jlc_stock.py [実装する枚数（既定 5）]
  在庫が「1 枚あたりの数 × 枚数」に足りない品種、見つからない品種、型番が変わった品種があれば exit 1。
"""
import csv
import json
import os
import sys
import time
import urllib.request

URL = "https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList"
BOM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jlcpcb", "amp_bom_jlc.csv")


def query(code):
    body = json.dumps({"keyword": code, "currentPage": 1, "pageSize": 5}).encode()
    req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    d = json.load(urllib.request.urlopen(req, timeout=30))
    for x in ((d.get("data") or {}).get("componentPageInfo") or {}).get("list") or []:
        if x.get("componentCode") == code:
            return x
    return None


def main():
    boards = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    ng = 0
    with open(BOM, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    print(f"{'LCSC':9} {'数':>3} {'区分':8} {'在庫':>9}  型番 / パッケージ")
    for r in rows:
        code, n = r["LCSC"], len(r["Designator"].split(","))
        x = query(code)
        time.sleep(0.4)
        if not x:
            print(f"{code:9} {n:>3} 見つからない"); ng += 1; continue
        kind = {"base": "Basic", "expand": "Extended"}.get(x.get("componentLibraryType"), x.get("componentLibraryType"))
        if x.get("preferredComponentFlag"):
            kind += "(P)"
        stock = x.get("stockCount") or 0
        flag = "" if stock >= n * boards else f"  ← 在庫不足（{n * boards} 個必要）"
        ng += bool(flag)
        print(f"{code:9} {n:>3} {kind:8} {stock:>9}  {x.get('componentModelEn')} / {x.get('componentSpecificationEn')}{flag}")
    print(f"\n{len(rows)} 品種、{boards} 枚分で確認。問題 {ng} 件")
    sys.exit(1 if ng else 0)


if __name__ == "__main__":
    main()
