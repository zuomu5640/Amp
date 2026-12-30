# 部品表（BOM）

2026-12-14 作成（案）。回路は `docs/circuit.md`、元になった EVM は TI SLOU457（Table 6、Figure 4）。

> **LCSC 番号・在庫・区分は、2026-12-15 に JLCPCB 公式の部品検索 API で確認済み**（回路図 Rev 0.3 の全 31 品種・79 個。結果は 4 章の末尾）。
> 型番・パッケージ・Basic/Extended の区分は、すべてこの表のとおりだった。在庫は日々変わるので、発注日（12/18）にもう一度確認する。

## 1. JLCPCB に実装してもらう部品（表面実装）

区分の B は Basic、E は Extended（1 品種ごとに部品の取り付け料がかかる）。

### パワーアンプ（TPA3128D2 まわり、EVM どおり）

| 用途 | 数 | 値・仕様 | 型番（候補） | LCSC（候補） | 区分 | EVM |
|---|---|---|---|---|---|---|
| アンプ IC | 1 | TPA3128D2、HTSSOP-32（DAP） | TPA3128D2DAPR（TI） | C473362 | E | U1 |
| 出力コイル | 4 | 10µH、定格 4.4A 以上、シールド、約12.5mm 角 | SRP1265A-100M（Bourns、10A / 16.5mΩ） | C840531 | E | L1–L4 |
| 〃（代替） | | | SMDRI127-100MT（5.4A / 21mΩ） | C9904 | E | |
| 出力フィルタ | 4 | 0.68µF 50V X7R 1206 | CC1206KKX7R9BB684（Yageo） | C145012 | E | C1,C13,C20,C25 |
| 出力 RC（C） | 4 | 0.01µF 50V X7R 0603 | 0603B103K500NT | C57112 | B | C2,C14,C21,C26 |
| 出力 RC（R） | 4 | 3.3Ω 1% 0603 | 0603WAF330KT5E（UniRoyal） | C22979 | E | R1–R3,R12 |
| スナバ（C） | 4 | 330pF 50V C0G 0603 | CL10C331JB8NNNC（Samsung） | C1664 | B | C28–C31 |
| スナバ（R） | 4 | 10Ω 1% 0805 | RC0805FR-0710RL（Yageo） | C96347 | E | R14–R17 |
| ブートストラップ | 4 | 0.22µF 50V X7R 0603（25V 以上） | CL10B224KB8NNNC（Samsung） | C64705 | E | C15–C18 |
| PVCC パスコン | 2 | 0.1µF 50V X7R 0603 | CC0603KRX7R9BB104（Yageo） | C14663 | B | C4,C10 |
| PVCC パスコン | 2 | 1000pF 50V C0G 0603 | CL10C102JB8NNNC（Samsung） | C163508 | E | C5,C11 |
| AVCC | 1 | 10µF 50V X7R 1210（35V 以上） | CS3225X7R106K500NRL | C2918502 | E | C6 |
| AVCC | 1 | 1µF 50V X5R 0603（EVM は 30V X7R） | CL10A105KB8NNNC（Samsung） | C15849 | B | C8 |
| GVDD | 1 | 1µF 50V X7R 0805 | CC0805KKX7R9BB105（Yageo） | C91185 | E | C24 |
| 入力 AC 結合 | 4 | 1µF 50V X7R 0805（INP×2、INN×2） | CC0805KKX7R9BB105（同上） | C91185 | E | C7,C12,C19,C22 |
| ゲイン 20dB | 1 | 5.6kΩ 1% 0603（GAIN/SLV → GND） | 0603WAF5601T5E（UniRoyal） | C23189 | B | （EVM は 26dB 設定） |
| SYNC | 1 | 4.7kΩ 1% 0603 | 0603WAF4701T5E（UniRoyal） | C23162 | B | R8（EVM は 0.1%） |
| SYNC | 1 | 47pF 50V C0G 0603 | CL10C470JB8NNNC（Samsung） | C1671 | B | C27 |
| SDZ_DRV 引き上げ | 1 | 22kΩ 1% 0603（5V へ） | 0603WAF2202T5E（UniRoyal） | C31850 | B | （EVM は 499kΩ → PVCC） |
| SDZ 直列 | 1 | 10kΩ 1% 0603（SDZ_DRV → SDZ） | 0603WAF1002T5E（UniRoyal） | C25804 | B | （TPS3808 の RESET 電流を 5mA 以下に） |

- PVCC の大容量コンデンサ（220µF 35V ×2）は、EVM と同じリード品で、手はんだにする（2 章）。
- **入っていない EVM の部品**：PLIMIT の半固定抵抗（R4、R6、C23）、MUTE のトランジスタ（Q1、R11、R18）、AM・MODSEL の設定用ヘッダと抵抗、タクトスイッチ、テストピン。この基板では各ピンを GND か GVDD に直結するため。

### 差動受け・ボリューム前後

| 用途 | 数 | 値・仕様 | 型番（候補） | LCSC（候補） | 区分 |
|---|---|---|---|---|---|
| オペアンプ | 1 | デュアル、SOIC-8 | NE5532DR（TI） | C7426 | B |
| Rin | 4 | 10kΩ **0.1%** 25ppm 0603 | RT0603BRD0710KL（Yageo） | C95204 | E |
| Rf | 4 | 3kΩ **0.1%** 0603 | RT0603BRB073KL（Yageo） | C860379 | E |
| 入力の直流カット | 4 | 22µF 35V 電解、表面実装 φ5 | EEE-FK1V220R（Panasonic） | C336199 | E |
| ボリューム手前の直流カット | 2 | 同上 | 同上 | C336199 | E |
| 入力のブリーダ | 4 | 100kΩ 1% 0603 | 0603WAF1003T5E（UniRoyal） | C25803 | B |
| Vref 分圧 | 2 | 1kΩ 1% 1206（各 約 0.12W） | 1206W4F1001T5E（UniRoyal） | C4410 | B |
| 電源 RC（R） | 1 | 100Ω 1% 1W 2512 | 25121WF1000T4E（UniRoyal） | C35218 | E |
| パスコン | 1 | 0.1µF 50V 0603 | CC0603KRX7R9BB104 | C14663 | B |

- オペアンプの電源 RC の 220µF は、手はんだのリード品（2 章）。

### ポップ音対策・電源

| 用途 | 数 | 値・仕様 | 型番（候補） | LCSC（候補） | 区分 |
|---|---|---|---|---|---|
| リセット IC | 1 | 可変しきい値、遅延コンデンサ付き、WSON-6 2×2mm | TPS3808G01DRVR（TI） | C477447 | E |
| 5V レギュレータ | 1 | 入力 30V、100mA、SOT-89 | 78L05G-AB3-R（UTC） | C71136 | B |
| 78L05 の入出力 | 2 | 1µF 50V 0603 | CL10A105KB8NNNC | C15849 | B |
| TPS3808 VDD | 1 | 0.1µF 50V 0603 | CC0603KRX7R9BB104 | C14663 | B |
| SENSE 分圧（上） | 1 | 510kΩ 1% 0603（しきい値 約21V。12/15 に 430kΩ から変更） | 0603WAF5103T5E（UniRoyal） | C23192 | B |
| SENSE 分圧（下） | 1 | 10kΩ 1% 0603 | 0603WAF1002T5E | C25804 | B |
| SDZ の変化を緩める | 1 | 0.1µF 50V 0603（SDZ → GND） | CC0603KRX7R9BB104 | C14663 | B |
| 遅延 CT | 1 | 330nF 25V X7R 0603 | 0603B334K250NT | C1615 | E（Preferred） |
| 逆接続保護 | 1 | ショットキー 40V 5A、SMA | SS54 | C22452 | B |
| LED の抵抗 | 1 | 10kΩ 1% 1206（24V で約 58mW） | 1206W4F1002T5E（UniRoyal） | C17902 | B |

### 個数の集計（JLCPCB 実装分）

| LCSC | 数 | | LCSC | 数 |
|---|---|---|---|---|
| C25804（10kΩ） | 2 | | C14663（0.1µF） | 5 |
| C91185（1µF 0805） | 5 | | C15849（1µF 0603） | 3 |
| C336199（22µF 電解） | 6 | | その他 | 各行の数 |

- Extended の品種は 16 種類（うち C1615 は Preferred Extended）。JLCPCB は Extended 1 品種ごとに取り付け料（1 回の発注で数ドル）がかかる。Preferred Extended は取り付け料がかからない扱いのことが多い。金額は発注画面で確認する。

## 2. 手はんだ部品・パネル部品・外装

2026-12-14〜15 に各店のページで見た価格（税込）と在庫。秋月の在庫は「通販購入可能数」。
**購入先は秋月電子と Digi-Key JP の 2 か所にまとめる**（ケースだけ別の店になる）。

- **2026-12-15 午後の再確認**：秋月の部品は、すべて商品ページで在庫ありを確認した（表の在庫数は確認時点のもの。大きな変化はない）。
- **Digi-Key JP の部品（ボリューム、ヒューズ）は、12/15 は再確認できていない**。自動アクセスがボット対策で止められるため。**注文前に、自分のブラウザで在庫を確認する**。
- 主要 IC の予備（TPA3128D2、TPS3808、NE5532、SRP1265A）も Digi-Key で買える想定。TPA3128D2 は 12/14 に在庫 4,983（`docs/amp-ic-selection.md`）。

### 基板に手はんだする部品

| 用途 | 数 | 品名・型番 | 店 | 単価 | 在庫 | 備考 |
|---|---|---|---|---|---|---|
| 4.4mm バランス入力ジャック | 1 | 日本ディックス NBA1-24-001（基板取付、L 型、検出スイッチ付き） | [秋月](https://akizukidenshi.com/catalog/g/g130256/) | ¥2,200 | 82 | 基板の後ろ端に付けて背面パネルから出す。寸法図は[秋月](https://akizukidenshi.com/goodsaffix/NBA1-24-001.pdf)。端子は T=L+、R1=L−、R2=R+、R3=R−、S=GND（JEITA RC-8141C） |
| PVCC の大容量コンデンサ | 2 | 220µF 35V 105℃ ルビコン ZLH（35ZLH220MEFC8X11.5、φ8×11.5、リプル 945mA） | [秋月](https://akizukidenshi.com/catalog/g/g102718/) | ¥20 | 11,776 | EVM の C3、C9 に相当 |
| オペアンプ電源の RC | 1 | 同上 | 同上 | ¥20 | | |
| 中点電圧 Vref（C12） | 1 | 同上 | 同上 | ¥20 | | 12/15 に表面実装 22µF から変更（合計 4 個） |
| ヒューズホルダー | 1 | MF-563（基板用、5×20mm） | [秋月](https://akizukidenshi.com/catalog/g/g114929/) | ¥70 | 1,753 | |
| ヒューズ | 2 | ミゼット管 φ5.2×20、250V 4A、リード線なし。冨士端子 FGMB250V4A（B種）。店にタイムラグ 4A があればそれ。4A がなければ 5A（FGMB250V5A） | マルツ店頭（通販のページは [40595](https://www.marutsu.co.jp/pc/i/40595/)） | 約¥50 | 未確認（マルツは自動アクセス拒否） | 1 本は予備。12/16 に変更：千石の Littelfuse 0215004.MXP が買えなかったので、マルツの店頭で買う。B種でよい理由は `docs/order-1220.md` |
| XH ポスト 2P（J3、LED） | 1 | B2B-XH-A(LF)(SN)（10 個入） | [秋月 112247](https://akizukidenshi.com/catalog/g/g112247/) | ¥10 | 103,109 | |
| XH ポスト 5P（J5、ボリューム） | 1 | B5B-XH-A(LF)(SN)（10 個入） | [秋月 112250](https://akizukidenshi.com/catalog/g/g112250/) | ¥15 | 20,311 | |
| XH ハウジング 2P | 1 | XHP-2（10 個入） | [秋月 112255](https://akizukidenshi.com/catalog/g/g112255/) | ¥5 | 97,733 | |
| XH ハウジング 5P | 1 | XHP-5（10 個入） | [秋月 112258](https://akizukidenshi.com/catalog/g/g112258/) | ¥15 | 20,737 | |
| XH 圧着済みコード | 1 | DG01032（XH⇔XH 200mm、赤 5 本・黒 5 本） | [秋月 131312](https://akizukidenshi.com/catalog/g/g131312/) | ¥220 | 103 | 片側を切ってパネル部品にはんだ付けする。電源とスピーカーは電流が大きい（最大 3A）ので、XH ではなく基板に直接はんだ付けする（J1・J2・J6・J7） |

### パネル部品

| 用途 | 数 | 品名・型番 | 店 | 単価 | 在庫 | 備考 |
|---|---|---|---|---|---|---|
| ボリューム | 1 | ALPS RK16312A0B85（2連 10kΩ、15A カーブ（対数）、Dカット軸 φ6×20mm、M7 ネジ、基板用ピン端子） | [Digi-Key](https://www.digikey.jp/ja/products/detail/alps-alpine/RK16312A0B85/21721497) | ¥1,239 | 865 | 仕様は [ALPS](https://tech.alpsalpine.com/e/products/detail/RK16312A0B85/) でも確認。ピン端子に線を直接はんだ付けする。**外形（ALPS 公式図面）**：本体 φ16、取付面から後ろ 12.1mm、ブッシュ M7×0.75 長さ 7mm、軸 φ6 長さ 20mm（Dカット幅 4.5、長さ 12）、回り止め突起 φ3（軸中心から 7.5mm、パネルに穴か突起を折る）。基板に直接付ける場合は軸中心が端子列から 12.5mm、端子 6 本 φ1.2 穴（5mm 間隔×2 列、取付面から 3.8mm） |
| つまみ（**確定**、2026-12-15） | 1 | サトーパーツ K-59-M-AG（φ30×16mm、アルミ削り出し、シルバー、イモネジ固定、天面スピン加工） | [秋月](https://akizukidenshi.com/catalog/g/g112530/) | ¥1,450 | 65 | 寸法と固定方法は合う。**指示線の有無は未確認、仕上げはヘアラインではない**（仕様書の好みとの違いは承知の上で採用）。ケースの高さ 43.6mm に対し、中央に付けると上下に約 6.8mm 余る。外した案 B：Cliff FC7254（φ25、指示線あり、外周ローレット、Digi-Key ¥906） |
| 電源スイッチ | 1 | 1MS1-T1-B1-M1-Q-N（トグル、28VDC 5A、取付穴 6.35mm） | [秋月](https://akizukidenshi.com/catalog/g/g103774/) | ¥160 | 19,862 | DC 定格が明記されているもの。3 端子のうち 2 端子を使う |
| DC ジャック | 1 | マル信 MJ-14SH（2.1mm、DC24V 3A、M8 ナット、樹脂ボディ） | [秋月](https://akizukidenshi.com/catalog/g/g131449/) | ¥190 | 1,768 | 定格は[資料](https://akizukidenshi.com/goodsaffix/MJ-14_5_SH.pdf)で確認。よく使われる MJ-10A などは 1A 以下で不可 |
| 電源 LED（パネル穴 φ3.0、`docs/wiring.md` 4.5） | 1 | 3mm 赤 OSR5JA3Z74A ＋ 薄型リング LED-3 ＋ 金具 SPK-4X20S-NI | 秋月（[LED](https://akizukidenshi.com/catalog/g/g111577/)、[リング](https://akizukidenshi.com/catalog/g/g105099/)、[金具](https://akizukidenshi.com/catalog/g/g105101/)） | 約¥90 | あり | 24V から 10kΩ で約 2mA |
| スピーカー端子 | 4 | MB-124-N（赤 2、黒 2） | 秋月（[赤](https://akizukidenshi.com/catalog/g/g114241/)、[黒](https://akizukidenshi.com/catalog/g/g114242/)） | ¥130 | 2,000 以上 | パネルの表裏とも ABS の絶縁座つき（[図面](https://akizukidenshi.com/goodsaffix/MB-124.pdf)）。**BTL の－端子をケースから絶縁できる**。パネル穴 約 φ8.3mm |

### 外装・電源

| 用途 | 品名・型番 | 店 | 価格 | 在庫 | 備考 |
|---|---|---|---|---|---|
| AC アダプタ | ATS065T-P240（24V 2.71A 65W、5.5/2.1mm、センター＋） | [秋月](https://akizukidenshi.com/catalog/g/g106962/) | ¥2,780 | 2,674 | 商品ページに PSE と無負荷電圧の記載がない。**届いたら本体の PSE マークを確認し、無負荷電圧をテスターで測る（26V 以下であること）** |
| ケース（**確定**、2026-12-15） | タカチ HEN110412S（外寸 111.2×43.6×120mm、シルバー、ヘアライン） | タカチのネット販売店一覧：モノタロウ、マルツ（「全品取扱い」）、エスエス無線など | ¥5,380（標準価格、税別。税込 約¥5,920） | 未確認 | 12/15 にタカチの製品一覧で現行品（販売終了ではない）と確認。各店の在庫は、自動アクセスが拒否されて未確認。下記「ケースの寸法」参照 |

### ケースの寸法（タカチの図面 [HEN110412S.pdf](https://www.takachi-el.co.jp/assets/attachments/images/HEN110412S.pdf) で確認）

- 内寸（有効寸法）：幅 96.2 × 高さ 38.6 × 奥行き 116mm。
  - タカチの製品一覧表の内幅 92.4mm は、図面では四隅のねじ受け（内側の底・天井から約 2.6mm 以内）の間の寸法。それ以外の高さでは内幅 96.2mm（2026-12-15、図面の読み取りで訂正）。
- 基板差込溝：左右の溝の間が 100.2mm。**幅 100mm の基板を溝に差し込む**。
- 前後パネル：112×44.1mm、アルミ板 t=2.0、皿ネジ M3×6 で 4 本留め。外して穴あけできる。
- 上下カバーはアルミ押出材 A6063S-T5、ヘアラインのアルマイト。ゴム足 4 個付き。

部品が入るかの見積もり（各部品の図面の寸法から）：

- 背面：スピーカー端子 MB-124 はつまみ φ12.8mm。4 個を 17mm 間隔で 68mm、DC ジャック（六角ナット 10mm）と 4.4mm ジャック（前面 8.5×6.95mm）を足して約 94mm。内幅 96.2mm に 1 列ではほとんど余裕がないので、2 段に分ける（上段にスピーカー端子 4 個、下段に 4.4mm ジャックと DC ジャック。4.4mm ジャックは基板取付なので下段になる）。位置は `docs/pcb-layout.md`。
- 前面：ボリューム本体 φ16mm を高さの中央に付けると、上下に約 11mm ずつ余る。電源スイッチと LED は問題なし。
- 基板：99.6×115mm、下から 2 番目の溝に差す（12/30 確認）（`docs/pcb-layout.md`）。**前面パネルの部品の下（前側 20mm）は高さ 4mm 以下の部品だけ**にする（220µF 電解は高さ 11.5mm なので置かない）。
- 4.4mm ジャック NBA1-24-001 は基板取付で、穴の中心は基板面から 3.25mm。背面パネルの穴の高さは、基板を差す溝の高さで決まる。
- 熱：通気穴はあけない（2026-12-16 決定、`docs/wiring.md` 6 章。普段の発熱は約 2W で、温度上昇は 5℃ ほど）。上面が熱くなるようなら、背面の上の端に φ4 を数個追加する。

検討して外した候補：

| 型番 | 外寸 | 外した理由 |
|---|---|---|
| HEN110520S（前の案 A） | 111.2×54.7×200mm | 大きすぎる。標準価格 ¥6,990（税別） |
| YM18-4-13（前の案 B、秋月 ¥1,750） | 180×40×130mm | 前後面が外せない。幅が広い |
| HEN110312S | 111.2×32.5×120mm | 内高 27.5mm で、ボリューム本体と電解コンデンサの余裕がない |
| YM15-4-10（秋月 ¥1,500） | 150×40×100mm | 幅が広く小さくならない。前後面が外せない |

### 概算（手はんだ部品と外装、税込、送料別）

| | 金額 |
|---|---|
| 手はんだ・パネル部品・アダプタ | 約¥9,900 |
| ケース HEN110412S | 約¥5,920 |
| **小計** | **約¥15,800** |

- JLCPCB（基板 5 枚＋実装＋部品＋送料）は未見積もり。発注画面で金額を確認する（Extended 部品の取り付け料を含めて、1 万円台半ばと見込んでいる）。
- 予算はアンプ本体で 25,000 円以内が目安。JLCPCB を足すと**超える可能性が高い**。

## 3. 発注前に確認すること

1. 発注日（12/18）に、下の 4 章の在庫をもう一度 API で確認する（Claude が行う）。特に在庫が数千個しかない TPA3128D2（C473362）、TPS3808（C477447）、SRP1265A（C840531）。
2. TPA3128D2 の在庫がなければ、予備の TPA3118D2DAPR（C46497）に差し替える（MODSEL は GND のままでよい）。
3. 在庫切れや差し替えがあれば、この表を更新してから回路図に入れる。

## 4. JLCPCB 在庫の確認結果（2026-12-15）

JLCPCB 公式の部品検索 API（`jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList`）で、LCSC 番号ごとに調べた値。単価は 1〜999 個のときの米ドル。

| LCSC | 型番 | メーカー | パッケージ | 区分 | 在庫 | 単価 |
|---|---|---|---|---|---|---|
| C473362 | TPA3128D2DAPR | Texas Instruments | HTSSOP-32-EP-6.1mm | Extended | 2,839 | $1.2107 |
| C840531 | SRP1265A-100M | BOURNS | SMD,13.5x12.5mm | Extended | 1,384 | $1.2058 |
| C9904 | SMDRI127-100MT | SXN(Shun Xiang Nuo Elec) | SMD,12.3x12.3mm | Extended | 12,343 | $0.2272 |
| C145012 | CC1206KKX7R9BB684 | YAGEO | 1206 | Extended | 15,316 | $0.0556 |
| C57112 | 0603B103K500NT | FH (Guangdong Fenghua Advanced Tech) | 0603 | Basic | 4,182,776 | $0.0041 |
| C22979 | 0603WAF330KT5E | UNI-ROYAL(Uniroyal Elec) | 0603 | Extended | 118,150 | $0.0026 |
| C1664 | CL10C331JB8NNNC | Samsung Electro-Mechanics | 0603 | Basic | 795,864 | $0.0131 |
| C96347 | RC0805FR-0710RL | YAGEO | 0805 | Extended | 1,153,643 | $0.0116 |
| C64705 | CL10B224KB8NNNC | Samsung Electro-Mechanics | 0603 | Extended | 483,991 | $0.0088 |
| C14663 | CC0603KRX7R9BB104 | YAGEO | 0603 | Basic | 35,656,974 | $0.0051 |
| C163508 | CL10C102JB8NNNC | Samsung Electro-Mechanics | 0603 | Extended | 314,864 | $0.0071 |
| C2918502 | CS3225X7R106K500NRL | Samwha Capacitor | 1210 | Extended | 83,701 | $0.1451 |
| C15849 | CL10A105KB8NNNC | Samsung Electro-Mechanics | 0603 | Basic | 14,713,682 | $0.0087 |
| C91185 | CC0805KKX7R9BB105 | YAGEO | 0805 | Extended | 320,171 | $0.0329 |
| C23189 | 0603WAF5601T5E | UNI-ROYAL(Uniroyal Elec) | 0603 | Basic | 658,325 | $0.002 |
| C23162 | 0603WAF4701T5E | UNI-ROYAL(Uniroyal Elec) | 0603 | Basic | 18,096,582 | $0.0016 |
| C1671 | CL10C470JB8NNNC | Samsung Electro-Mechanics | 0603 | Basic | 948,935 | $0.0057 |
| C25804 | 0603WAF1002T5E | UNI-ROYAL(Uniroyal Elec) | 0603 | Basic | 44,359,525 | $0.0017 |
| C7426 | NE5532DR | Texas Instruments | SOIC-8 | Basic | 169,730 | $0.1038 |
| C95204 | RT0603BRD0710KL | YAGEO | 0603 | Extended | 1,823,764 | $0.0236 |
| C860379 | RT0603BRB073KL | YAGEO | 0603 | Extended | 10,119 | $0.1731 |
| C336199 | EEEFK1V220R | PANASONIC | SMD,D5xL5.8mm | Extended | 13,278 | $0.1788 |
| C25803 | 0603WAF1003T5E | UNI-ROYAL(Uniroyal Elec) | 0603 | Basic | 18,004,771 | $0.002 |
| C35218 | 25121WF1000T4E | UNI-ROYAL(Uniroyal Elec) | 2512 | Extended | 16,578 | $0.0411 |
| C477447 | TPS3808G01DRVR | Texas Instruments | WSON-6-EP(2x2) | Extended | 2,755 | $0.9804 |
| C71136 | 78L05G-AB3-R | UTC(Unisonic Tech) | SOT-89-3 | Basic | 297,815 | $0.0773 |
| C321905 | RS-03K4303FT | FH (Guangdong Fenghua Advanced Tech) | 0603 | Extended | 30,837 | $0.0017 |
| C23192 | 0603WAF5103T5E | UNI-ROYAL(Uniroyal Elec) | 0603 | Basic | 809,693 | — |
| C1615 | 0603B334K250NT | FH (Guangdong Fenghua Advanced Tech) | 0603 | Preferred Extended | 123,608 | $0.0155 |
| C22452 | SS54 | MDD(Microdiode Semiconductor) | SMA(DO-214AC) | Basic | 1,113,253 | $0.0435 |
| C17902 | 1206W4F1002T5E | UNI-ROYAL(Uniroyal Elec) | 1206 | Basic | 1,810,713 | $0.0055 |
| C46497 | TPA3118D2DAPR | Texas Instruments | HTSSOP-32-EP-6.1mm | Extended | 25,422 | $1.2173 |

- C9904（出力コイルの代替）と C46497（TPA3118D2、予備）は、使うときのための参考。
- C321905（430kΩ）は 12/15 の変更で使わなくなった。代わりの C23192（510kΩ）は同じ日に API で確認した（単価は未取得）。

### 回路図 Rev 0.3 の全品種（2026-12-15 午後に再確認）

回路図から LCSC 番号を抜き出し（31 品種・79 個）、API で 1 つずつ確認した。

- 31 品種すべて、JLCPCB の部品ライブラリにあり（`componentSource` = shop）、購入・実装できる（`isBuyComponent` = 1、`noBuyReason` なし）。
- 型番は回路図の MPN と、パッケージはフットプリントと、すべて一致した。
- 区分：Extended 15 品種 ＋ Preferred Extended 1 品種（C1615）、残りは Basic。
- 手はんだ部品（LCSC 番号なし）は 12 個：J1〜J7、F1、C10・C12・C36・C37（220µF リード品）。

| LCSC | 型番 | パッケージ | 区分 | 在庫 | 数（1 枚） | 回路図 |
|---|---|---|---|---|---|---|
| C1615 | 0603B334K250NT | 0603 | Preferred Extended | 121,259 | 1 | C23 |
| C1664 | CL10C331JB8NNNC | 0603 | Basic | 787,061 | 4 | C50,C51,C52,C53 |
| C1671 | CL10C470JB8NNNC | 0603 | Basic | 943,123 | 1 | C35 |
| C4410 | 1206W4F1001T5E | 1206 | Basic | 1,698,764 | 2 | R21,R22 |
| C7426 | NE5532DR | SOIC-8 | Basic | 171,963 | 1 | U1 |
| C14663 | CC0603KRX7R9BB104 | 0603 | Basic | 34,638,806 | 5 | C38,C39,C11,C22,C24 |
| C15849 | CL10A105KB8NNNC | 0603 | Basic | 14,355,889 | 3 | C43,C20,C21 |
| C17902 | 1206W4F1002T5E | 1206 | Basic | 1,935,358 | 1 | R30 |
| C22452 | SS54 | SMA(DO-214AC) | Basic | 1,104,668 | 1 | D1 |
| C22979 | 0603WAF330KT5E | 0603 | Extended | 110,169 | 4 | R44,R45,R46,R47 |
| C23162 | 0603WAF4701T5E | 0603 | Basic | 17,757,039 | 1 | R32 |
| C23189 | 0603WAF5601T5E | 0603 | Basic | 656,050 | 1 | R31 |
| C23192 | 0603WAF5103T5E | 0603 | Basic | 809,561 | 1 | R23 |
| C25803 | 0603WAF1003T5E | 0603 | Basic | 17,840,898 | 4 | R1,R2,R3,R4 |
| C25804 | 0603WAF1002T5E | 0603 | Basic | 43,594,957 | 2 | R24,R26 |
| C31850 | 0603WAF2202T5E | 0603 | Basic | 2,308,606 | 1 | R25 |
| C35218 | 25121WF1000T4E | 2512 | Extended | 16,259 | 1 | R20 |
| C57112 | 0603B103K500NT | 0603 | Basic | 4,109,928 | 4 | C58,C59,C60,C61 |
| C64705 | CL10B224KB8NNNC | 0603 | Extended | 476,670 | 4 | C44,C45,C46,C47 |
| C71136 | 78L05G-AB3-R | SOT-89-3 | Basic | 296,167 | 1 | U3 |
| C91185 | CC0805KKX7R9BB105 | 0805 | Extended | 317,561 | 5 | C30,C32,C31,C33,C34 |
| C95204 | RT0603BRD0710KL | 0603 | Extended | 1,789,571 | 4 | R10,R12,R14,R16 |
| C96347 | RC0805FR-0710RL | 0805 | Extended | 1,133,286 | 4 | R40,R41,R42,R43 |
| C145012 | CC1206KKX7R9BB684 | 1206 | Extended | 15,316 | 4 | C54,C55,C56,C57 |
| C163508 | CL10C102JB8NNNC | 0603 | Extended | 313,073 | 2 | C40,C41 |
| C336199 | EEEFK1V220R | SMD,D5xL5.8mm | Extended | 13,273 | 6 | C1,C2,C5,C3,C4,C6 |
| C473362 | TPA3128D2DAPR | HTSSOP-32-EP-6.1mm | Extended | 2,840 | 1 | U2 |
| C477447 | TPS3808G01DRVR | WSON-6-EP(2x2) | Extended | 2,755 | 1 | U4 |
| C840531 | SRP1265A-100M | SMD,13.5x12.5mm | Extended | 1,351 | 4 | L1,L2,L3,L4 |
| C860379 | RT0603BRB073KL | 0603 | Extended | 10,119 | 4 | R11,R13,R15,R17 |
| C2918502 | CS3225X7R106K500NRL | 1210 | Extended | 81,525 | 1 | C42 |

