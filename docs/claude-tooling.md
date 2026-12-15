# Claude Code の道具立て（ツール運用ルール）

このファイルは、Claude Code がこのプロジェクトで使う道具と、使わない道具を定めたものです。
根拠は `reports/KiCad JLCPCB向けClaudeツール調査.md`（2026-12-14 調査）にあります。
方針が変わったら、このファイルを更新します。

## 基本方針

- Claude は**検査・計算・データシートとの照合**に専念する。基板ファイル（`.kicad_pcb`）は、ユーザーの依頼で `hardware/gen_pcb.py` から生成した（2026-12-15、配線まで）。ユーザーが KiCad GUI で直し始めたあとは、Claude は書き換えない。
- 回路図 `hardware/amp.kicad_sch` は例外で、ユーザーの依頼により Claude が `hardware/gen_sch.py` で生成した（12/15）。生成のたびに ERC と、ネットリストと意図した接続との照合を行う（手順は `hardware/README.md`）。ユーザーが GUI で編集し始めたら、以後は生成し直さない。
- Claude が新しく作ってよい KiCad ファイルは、ライブラリ（`.kicad_sym` / `.kicad_mod`）など、ユーザーが編集中でない別ファイルだけ。
- 締切（12/18 発注）までは、「設計を自動化する道具」は入れない。入れるのは「読み違えを防ぐ道具」と「検査の漏れを防ぐ道具」だけ。

## 使う道具（優先順）

1. **公式 kicad-cli**：ERC・DRC・回路図と基板の照合・PDF・レンダー画像・ガーバー・BOM/CPL の出力に使う。
   - **ユーザーの PC（Windows 11 Home）で動くセッション**：KiCad **10.0.7** がインストール済み。`"C:/Program Files/KiCad/10.0/bin/kicad-cli.exe"` をそのまま使う（Docker は不要）。2026-12-14 確認。
   - **クラウド環境のセッション**：apt で入る KiCad は 7.0.11 で古いため使わない。公式 Docker イメージ `kicad/kicad:<版>` を registry-1.docker.io から取得して展開し、chroot で動かす。版はユーザーの KiCad と同じ 10 系にする。
   - ERC/DRC には必ず `--exit-code-violations` を付ける。付けないと、違反があっても exit 0 になる。
     - `kicad-cli sch erc --format json --severity-all --exit-code-violations`
     - `kicad-cli pcb drc --format json --schematic-parity --exit-code-violations`
   - 実行前に `/usr/share/kicad/template/{sym,fp}-lib-table` を `~/.config/kicad/<版>/` にコピーする。コピーしないと偽の警告が大量に出る。
   - 基板画像は `kicad-cli pcb render --side top|bottom` で PNG にし、Read で見てレビューする。
2. **aklofas/kicad-happy**（Claude Code プラグイン）：設計レビューに使う。KiCad 本体なしで動く。
   - 同梱の LCSC・JLCPCB・データシート取得スキルは、外部接続が拒否されるため動かない。
3. **データシート読解**：`anthropic-skills:pdf` スキル（導入済み）と I-CAN-hack/pdf-mcp。
   - データシートは `docs/datasheets/` に置く。
   - 推奨回路・推奨レイアウト図はページ画像として読み、回路図・基板画像と突き合わせる。
4. **SPICE（任意）**：ngspice で出力 LC フィルタを検算する。メーカー推奨の定数をそのまま使うなら省略してよい。

## 使わない道具とその理由

- **回路図・基板を書き換える KiCad MCP**（mixelpixx/KiCAD-MCP-Server など）：ユーザーの GUI 編集とぶつかる。IPC API 系は GUI がないと動かない。
- **JLCPCB / LCSC 部品検索の MCP、easyeda2kicad、JLC2KiCad_lib**：クラウド環境では jlcpcb.com・lcsc.com・easyeda.com などへの接続が拒否される（ローカル環境では、上の公式 API を直接使う）。また、オフライン DB（jlcparts）の在庫情報は古いことが多い。
- **全自動の設計スキル**：「メーカー推奨回路に従い、独自の工夫は最小限」という方針に合わない。

## 部品選定と BOM/CPL の流れ

1. Claude がデータシートをもとに、候補の型番と LCSC 番号（C番号）を挙げる。
2. Claude が JLCPCB 公式の部品検索 API で、在庫・Basic/Extended の区分・型番・パッケージを確認する（ローカル環境では接続できる。2026-12-15 確認）。結果は `docs/bom.md` に日付つきで書く。ユーザーに確認作業を回さない。
   - `POST https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList`、本文 `{"keyword":"C22979","currentPage":1,"pageSize":5}`
   - 返り値の `componentLibraryType`（`base`=Basic、`expand`=Extended）、`preferredComponentFlag`、`stockCount`、`componentModelEn`、`componentSpecificationEn` を見る
   - 確定した LCSC 番号は、回路図の `LCSC` フィールドに入れる
3. ユーザーが Bouni/kicad-jlcpcb-tools（GUI プラグイン）で BOM/CPL を出力する。
4. Claude が出力された CSV を検査する。確認項目は、LCSC 番号の抜け、裏面の部品、回転角、回路図と基板の部品の対応。kicad-cli で独立に作った BOM/CPL とも突き合わせる。
5. 最後に、ユーザーが JLCPCB の発注画面で部品配置のプレビューを目で確認する。この確認はどのツールを使っても省けない。

## 音質（小音量時の静けさ）の確認

D 級アンプやオーディオに特化した Claude 用スキルは存在しない。そのため、グランドの分け方、バランス入力の受け方、ポップノイズ、残留ノイズは、**データシートの推奨レイアウトと基板画像を突き合わせて**確認する。これは発注前チェックで最も重要な工程として扱う。

## 未確定事項（ユーザーに確認中）

- ~~ユーザーの KiCad のバージョンと OS~~ → KiCad 10.0.7、Windows 11 Home（2026-12-14 確認済み）。
- KiCad プロジェクトを `hardware/` に push する運用にするか。
- 部品の在庫確認を目視にするか、接続許可リストに JLCPCB 関連ホストを追加するか。
- kicad-cli を SessionStart フックで入れるか、クラウド環境のセットアップスクリプトで入れるか。
- GitHub Actions の CI を追加するか。
