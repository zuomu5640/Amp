# hardware — KiCad プロジェクト

- `amp.kicad_pro` / `amp.kicad_sch`：回路図（A3・1 枚）。`amp.pdf` はその PDF。ユーザーの依頼で Claude が `gen_sch.py` で生成した（2026-12-15）。
- `lib/`：プロジェクト専用ライブラリ（シンボル・フットプリント）。説明は `lib/README.md`。
- `gen_sch.py`：回路図の生成スクリプト。接続は `docs/circuit.md` と TI EVM（SLOU457）の回路図に基づく。
- `amp.kicad_pcb`：基板。外形・部品配置・配線・ベタ（GND と +24V）・GND ビア・禁止領域・線幅の決まりを `gen_pcb.py` で生成した（2026-12-15。ユーザーの依頼で配線まで）。説明は `docs/pcb-layout.md`。
- `gen_pcb.py`：基板の生成スクリプト。回路図から kicad-cli でネットリストを書き出し、部品とネットはそれに従う。配置は中の表 `PLACE`、配線は関数 `route()`、GND ビアの自動配置は `stitch()`。**ユーザーが基板を編集し始めたら実行しない**（上書きになる）。
- `export_jlc.py`：JLCPCB に上げるファイル（`jlcpcb/` のガーバー zip・BOM・CPL）を作る。KiCad 付属の Python で実行。
- `check_jlc_stock.py`：`jlcpcb/amp_bom_jlc.csv` の全品種の在庫を JLCPCB の API で確かめる。
- `print/amp_1to1_top.pdf`：基板の表面の 1:1 印刷用（A4 横、実際のサイズで印刷）。
- `check_netlist.py`：生成した回路図のネットリストと、正解データ `intended_nets.json` とを照合するスクリプト。

## 回路図の作り方

人が読んで接続と意図が分かることを優先している（A3・1 枚）。

- 信号は左から右へ流れる：4.4mm ジャック → 差動受け → ボリューム → パワーアンプ → 出力フィルタ → スピーカー端子。
- 配線は、基本は線で直接つないでいる。線が長く回り込んで見にくくなる所だけネットラベルにした：VREF（中点電圧）、SDZ（起動信号）、VOL_L・VOL_R（ボリュームのワイパー → パワーアンプ入力）。GND、+24V、+5V は電源記号。
- 部品は役割ごとにまとめて並べている。出力は 4 系統とも、ブートストラップ → スナバ → LC フィルタ → ゾーベル の順。
- 各ブロックに、値の根拠や配置の注意を短い注記で書いている（ゲイン、しきい値、パスコンを置くピンなど）。
- TPA3128D2 のシンボルは、線を素直に引けるようにピンを機能ごとに並べている（番号は実物どおり）。
- 使わないピンには未接続マークを付けた（ジャックの B/TC、TPS3808 の MR）。
- 部品は `amp:` ライブラリのものを使っている。LCSC 番号、MPN、フットプリントはシンボルに入っている。
- 次の部品はパネル側への配線用で、フットプリントを `gen_sch.py` の中で指定している。
  - J1（DC ジャック）、J2（電源スイッチ）、J6・J7（スピーカー）：はんだ付け線
  - J3（LED）：JST XH 2P
  - J5（ボリューム）：JST XH 5P
- `intended_nets.json` は、全ピンの接続先を書いた正解データ。`docs/circuit.md` から起こし、検証エージェントがデータシート・評価基板の回路図と照合済み。図の描き方を変えても、これと一致することを確かめる。

## 作り直しと検査

ユーザーが GUI で回路図を編集し始めたら、以後は作り直さない（上書きになる）。

```sh
cd hardware
python -I -X utf8 lib/gen_lib.py lib           # ライブラリ
python -I -X utf8 gen_sch.py                    # 回路図
kicad-cli sch erc --format json --severity-all --exit-code-violations -o <作業フォルダ>/erc.json amp.kicad_sch
kicad-cli sch export netlist --format kicadsexpr -o <作業フォルダ>/amp.net amp.kicad_sch
python -I -X utf8 check_netlist.py <作業フォルダ>/amp.net intended_nets.json
```

クラウド環境では、Windows の KiCad の代わりに公式 Docker イメージ `kicad/kicad:10.0.7` の中で同じ手順を実行する。そのとき、環境変数 `KICAD_SHARE=/usr/share/kicad` を設定する（`gen_lib.py`・`gen_sch.py` が標準ライブラリを読む場所）。

2026-12-15 の結果（Rev 0.3：R23 を 510kΩ に変更、SDZ に R26・C24 を追加して SDZ_DRV と分離、Vref を 1kΩ ＋ 220µF に変更）は次のとおり。

- ERC：違反 0 件（警告も 0 件）。
- ネットリスト照合：233 ピンすべてが意図どおり。分裂、短絡、未接続のどれもない。

## 基板の生成と検査

ユーザーが GUI で基板を編集し始めたら、以後は作り直さない（上書きになる）。`gen_pcb.py` は pcbnew モジュールを使うので、KiCad 付属の Python で実行する。

```sh
cd hardware
"C:/Program Files/KiCad/10.0/bin/python.exe" -I -X utf8 gen_pcb.py     # 基板（amp.kicad_pcb と amp.kicad_pro の基板設定）
kicad-cli pcb drc --schematic-parity --severity-all --format json -o <作業フォルダ>/drc.json amp.kicad_pcb
```

2026-12-15 の結果（配線後）：部品 91 個・ネット 61 本が回路図と一致（回路図との照合の問題 0 件）。DRC 違反 0 件（警告も 0 件）。未配線 0 件。くわしくは `reports/基板検証_2026-12-15.md`。

## シミュレーション（`sim/`）

KiCad 同梱の `ngspice.dll` で回路の一部を検算するデッキ。`run_ngspice.py` で実行する（ngspice 単体のインストールは不要）。

- `diff_receiver_ac.cir`：差動受けの周波数特性
- `power_on_off.cir`：電源オン・オフ時のアンプ入力の電圧（ポップ音の目安）
- `output_filter_ac.cir`：出力 LC フィルタの周波数特性
- `vref_cmrr_ac.cir`：差動受けの同相除去（CMRR）と VREF のインピーダンス（ngspice 単体でも動く）
- `sdz_slew.cir`：SDZ の変化の速さと、TPS3808 の RESET ピンの電流（ngspice 単体で `ngspice -b` でも動く）

2026-12-15 の検証結果は `reports/回路図検証_2026-12-15.md`。
