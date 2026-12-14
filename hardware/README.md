# hardware — KiCad プロジェクト

- `amp.kicad_pro` / `amp.kicad_sch`：回路図（A2・1 枚）。ユーザーの依頼で Claude が `gen_sch.py` で生成した（2026-12-15）。
- `lib/`：プロジェクト専用ライブラリ（シンボル・フットプリント）。説明は `lib/README.md`。
- `gen_sch.py`：回路図の生成スクリプト。接続は `docs/circuit.md` と TI EVM（SLOU457）の回路図に基づく。
- `check_netlist.py`：生成した回路図のネットリストと、意図した接続とを照合するスクリプト。

## 回路図の作り方

- 部品は機能ブロックごとに並べた：電源入力、入力と差動受け、オペアンプ電源、ポップ音対策、パワーアンプ。
- 配線は主にネットラベルでつないでいる。ピンごとに短い線を出し、ラベルを付けている。
- GND、+24V、+5V は電源記号でつないでいる。
- 直列の部品は線で直結している。スナバ、ゾーベル、SYNC の RC、VREF と SENSE の分圧がこれにあたる。
- 使わないピンには未接続マークを付けた（ジャックの B/TC、TPS3808 の MR）。
- 部品は `amp:` ライブラリのものを使っている。LCSC 番号、MPN、フットプリントはシンボルに入っている。
- 次の部品はパネル側への配線用で、フットプリントを `gen_sch.py` の中で指定している。
  - J1（DC ジャック）、J2（電源スイッチ）、J6・J7（スピーカー）：はんだ付け線
  - J3（LED）：JST XH 2P
  - J5（ボリューム）：JST XH 5P
- J2 は電源スイッチへの 2 本の線で、1=+24V、2=VIN_F。スイッチなので向きはない。

## 作り直しと検査

ユーザーが GUI で回路図を編集し始めたら、以後は作り直さない（上書きになる）。

```sh
cd hardware
python -I -X utf8 lib/gen_lib.py lib           # ライブラリ
AMP_SCRATCH=<作業フォルダ> python -I -X utf8 gen_sch.py   # 回路図＋intended_nets.json
kicad-cli sch erc --format json --severity-all --exit-code-violations -o <作業フォルダ>/erc.json amp.kicad_sch
kicad-cli sch export netlist --format kicadsexpr -o <作業フォルダ>/amp.net amp.kicad_sch
python -I -X utf8 check_netlist.py <作業フォルダ>/amp.net <作業フォルダ>/intended_nets.json
```

2026-12-15 の結果は次のとおり。

- ERC：違反 0 件（警告も 0 件）。
- ネットリスト照合：229 ピンすべてが意図どおり。分裂、短絡、未接続のどれもない。
