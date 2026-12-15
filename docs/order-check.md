# 発注前チェック（JLCPCB 基板＋実装）

2026-12-15 実施（Claude）。対象は `hardware/amp.kicad_pcb`（`gen_pcb.py` の出力のまま。GUI での編集なし）、回路図 Rev 0.3。

## 結論

- **Claude 側で調べられることは全部済み。発注を止める問題は見つからなかった。**
- 残っているのはユーザーの作業 3 つ：①JLCPCB の実装プレビューで向きを見る（下の 4 章の表と比べる）、②12/18 当日に在庫確認を 1 回流す（Claude）、③部品が手元にあれば 1:1 印刷で当ててみる（任意）。

## 1. 調べたことと結果

| 項目 | 方法 | 結果 |
|---|---|---|
| ERC | `kicad-cli sch erc --severity-all --exit-code-violations` | 違反 0 |
| DRC・未配線・回路図との照合 | `kicad-cli pcb drc --schematic-parity --severity-all --exit-code-violations` | すべて 0 |
| 外形 | 基板の外形線 | 99.6 × 115.0mm、2 層、1.6mm |
| IC のピン番号 | 基板のパッド→ネットを、データシートのピン表と比べた | TPA3128D2 の 1–33 番、TPS3808（WSON 版）1=VDD・2=SENSE・3=CT・4=MR・5=GND・6=RESET・7=EP、NE5532、78L05（1=OUT・2=GND・3=IN）、SS54（1=K）すべて一致 |
| フットプリントの寸法 | `hardware/lib/README.md` の照合（12/15、メーカー図面・TI ランドパターン）を、今の基板が同じ部品を使っていることで確認 | 一致 |
| 電解コンデンサの極性 | 各コンデンサの + 側の直流電圧を回路から確認 | 表面実装 C1–C6：+ がオペアンプ側（約 12V）、− がジャック・ボリューム側（0V）で正しい。手はんだ C10・C12・C36・C37：+ が電源側 |
| スピーカー端子の表示 | ネット | J7 の「+」＝1 番＝OUTPR、J6 の「+」＝1 番＝OUTPL。正しい |
| J4 の位置 | フットプリントの外形線 | 基準面が後ろの端から 1.0mm 内側、先端が 2.5mm 外。背面パネル（内面 0.5mm、厚さ 2mm）の外面とそろう |
| 穴径 | ドリルデータ | 220µF の足 φ0.6 → 0.8mm、ヒューズホルダー 1.2×0.4 → 1.5mm、電線 0.75sq → 1.6mm、XH → 0.95/1.0mm、J4 は長穴 1.5×0.8mm。ビア 0.6/0.3mm と 0.8/0.4mm。すべて JLCPCB の標準範囲 |
| ガーバーと部品位置の座標 | ガーバーの外形の座標と CPL を比べた | どちらも KiCad の絶対座標（外形 X 100–199.6、Y −50〜−165）。ずれない |
| BOM・CPL | `hardware/export_jlc.py` で作成 | 実装 79 個・31 品種。裏面の部品なし。LCSC 番号の抜けなし。手はんだ部品（C10・C12・C36・C37・F1・J1〜J7）は入っていない。品種ごとの数は `docs/bom.md` と一致 |
| 在庫 | `hardware/check_jlc_stock.py 5`（JLCPCB 公式 API） | 31 品種すべて、5 枚分の在庫あり。少ないもの：SRP1265A（C840531）1,353、TPS3808（C477447）2,755、TPA3128D2（C473362）2,840 |
| 音質に関わる配置 | `reports/基板検証_2026-12-15.md`（TI の推奨レイアウトとの照合、GND の電位差の計算） | 問題なし |

## 2. JLCPCB に上げるファイル（`hardware/jlcpcb/`）

| ファイル | 中身 | 上げる場所 |
|---|---|---|
| `amp_gerbers.zip` | ガーバー 9 層＋ドリル（PTH・NPTH） | 最初の「Add gerber file」 |
| `amp_bom_jlc.csv` | BOM（Comment, Designator, Footprint, LCSC） | PCB Assembly の「Add BOM File」 |
| `amp_cpl_jlc.csv` | 部品位置（Designator, Mid X, Mid Y, Layer, Rotation） | PCB Assembly の「Add CPL File」 |

基板を直したら、作り直す：

```sh
cd hardware
"C:/Program Files/KiCad/10.0/bin/python.exe" -I -X utf8 export_jlc.py
python -I -X utf8 check_jlc_stock.py 5
```

## 3. 注文画面の設定

| 項目 | 設定 |
|---|---|
| Base Material | FR-4 |
| Layers | 2 |
| Dimensions | 99.6 × 115mm（ガーバーから自動で入る） |
| PCB Qty | 5（最小） |
| PCB Thickness | 1.6mm |
| Outer Copper Weight | 1oz |
| Surface Finish | HASL（lead free）か ENIG。どちらでもよい |
| Remove Order Number | どちらでもよい（基板の空いた所に番号が印刷されるだけ） |
| PCB Assembly | ON。**Assemble top side** |
| PCBA Qty | 2（最小）。2 枚目は予備として持っておける |
| Tooling holes | 「Added by JLCPCB」。位置の確認が来たら、前側の帯（y 95–115、部品なし）か基板の空いた所なら了承する |
| Confirm Parts Placement | **Yes**（JLCPCB の技術者が向きを直した結果を、発注前にもう一度見られる） |

## 4. 実装プレビューで見る向き（答え）

プレビューは KiCad の画面と同じ向き（**上が後ろ＝背面パネル側、4.4mm ジャックが左上**）。座標は基板の左後ろの角からの mm。
**向きを間違えると壊れる部品だけ**を挙げる。抵抗・セラミックコンデンサ・インダクタは向きがない。

| 部品 | 場所（x, y） | 正しい向き |
|---|---|---|
| U2 TPA3128D2 | (43, 57.5)、基板の中央 | 1 番ピンの丸印が**左上** |
| U1 NE5532 | (18, 45.5) | 1 番ピンの丸印が**左上** |
| U4 TPS3808 | (33.6, 47.5)、2mm 角 | 1 番ピンが**左上** |
| U3 78L05 | (34.5, 41.5) | 足 3 本が**右側に縦 1 列**、幅の広いタブが**左**。1 番（OUT）が右下、3 番（IN）が右上 |
| D1 SS54 | (89.5, 52.3)、右端 | カソードの帯が**右** |
| C1〜C4 22µF | y 27 に 4 個並ぶ | **+ が下（前）**。黒い印（− 側）が上 |
| C5・C6 22µF | (12, 59.5)・(24, 59.5) | **+ が上（後ろ）**。黒い印（− 側）が下 |

- JLCPCB は部品ごとに「0°」の向きが KiCad と違うことがある。プレビューで上の表と違う向きの部品があれば、その部品を選んで回転ボタンで直す（よくあるのは 90° か 180° のずれ）。
- 迷ったら、その部品の画面を写して Claude に見せる。

## 5. ユーザーの作業（任意）

- 基板の 1:1 印刷：`hardware/print/amp_1to1_top.pdf`（A4 横）。**印刷の倍率は「実際のサイズ（100%）」**。外形が 99.6×115mm になっているか定規で測ってから使う。
  - 手はんだ部品（ヒューズホルダー・XH・220µF・4.4mm ジャック）はまだ買っていないので、12/18 の発注前に当てることはできない。寸法はメーカー図面と照合済み（`hardware/lib/README.md`）なので、発注は止めない。
- ケースの溝の幅・高さの実測：ケースが届いてから。基板は左右 0.3mm ずつ余裕がある（`docs/pcb-layout.md` 2 章）。

## 6. まだ確かめられていないこと

- JLCPCB 側の回転の補正（4 章、発注画面でしか見られない）。
- ケースの溝の実寸（図面の読み取り ±0.5mm）。
- 実機の音・発熱・不要輻射（`reports/基板検証_2026-12-15.md` 4 章）。
