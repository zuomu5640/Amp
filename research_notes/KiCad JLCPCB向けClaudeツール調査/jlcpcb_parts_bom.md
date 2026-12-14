# JLCPCB/LCSC 部品検索・ライブラリ取得・BOM/CPL 生成ツール（Claude Code から使えるもの）

調査日：2026-12-14。スター数と最終 push 日は GitHub Search API（`gh api search/repositories`）の当日の値。「最終 push」はリポジトリへの最終 push 日で、厳密な最終コミット日ではない（このセッションでは `repos/{o}/{r}` エンドポイントが 403 になり、コミット履歴は取れなかった）。README は raw.githubusercontent.com から取得した。

**このコンテナ固有の重要な制約（実測）**：このクラウドセッションのネットワークでは github.com / raw.githubusercontent.com / pypi.org には届くが、`jlcsearch.tscircuit.com`、`easyeda.com`、`modules.easyeda.com`、`wmsc.lcsc.com`、`jlcpcb.com`、`yaqwsx.github.io`、`cdfer.github.io`、`bouni.github.io`、`kibot.readthedocs.io` へはエージェントプロキシが拒否した（HTTP 403「no rule allows host」、readthedocs は DNS 解決不可）。したがって以下のツールは**どれも現状のままでは動かない**。部品データや EasyEDA のモデルを取得するには、環境のネットワーク許可リストにこれらのホストを追加する必要がある。

## (a) JLCPCB/LCSC 部品検索用の MCP サーバー・CLI はどれがあるか

### 要点
JLCPCB 専用の MCP サーバーは多いが、ほとんどがスター数十以下で 2025〜2026 年に作られた新しい個人プロジェクトである。データの取り方は主に 3 つ。①yaqwsx/jlcparts のオフライン SQLite（ローカル検索）に、jlcpcb.com / wmsc.lcsc.com の非公式エンドポイントで在庫を補う「ハイブリッド型」、②tscircuit の jlcsearch 公開 API、③JLCPCB 公式 Open API（認証が必要で、利用には審査がある）。Claude Code 向けには、**ititti-es/jlcparts-mcp や Eyalm321/jlcpcb-mcp のようなハイブリッド型**か、**hulryung/jlcpcb-skill-mcp（jlcsearch を使う Claude Code プラグイン）**が適している。ただしどれも小規模プロジェクトなので、成熟度にはリスクがある。

### 出典つきの調査結果

| リポジトリ | ★ | 最終 push | ライセンス | 種類・導入方法 | データ源 | 備考 |
|---|---|---|---|---|---|---|
| [nvsofts/jlcpcb-parts-mcp](https://github.com/nvsofts/jlcpcb-parts-mcp) | 33 | 2025-04-20 | GPL-3.0 | Python MCP（`server.py`。環境変数 `JLCPCB_DB_PATH` が必要） | yaqwsx/jlcparts の分割 ZIP `cache.sqlite3`（2025 年 4 月時点で cache.z19 まで） | 日本語の README。2025-04 以降は更新が止まっている。新しい jlcparts のスキーマ（後述の source-db-v2）に対応しているかは不明 |
| [peterb154/jlcpcb-search-mcp](https://github.com/peterb154/jlcpcb-search-mcp) | 10 | 2026-04-29 | 表示なし | Python MCP。PyPI の `jlcpcb-search-mcp` 1.2.1（2026-04-29） | jlcparts から作るローカル SQLite（45 万件以上）＋ `wmsc.lcsc.com` のライブ在庫・価格 | ツールは `search_components`（`basic_only`、`min_stock` などで絞り込み）と `get_component_details` |
| [Eyalm321/jlcpcb-mcp](https://github.com/Eyalm321/jlcpcb-mcp) | 3 | 2026-12-13 | MIT | Node MCP（`npx -y jlcpcb-mcp`） | jlcparts から作る SQLite（初回に約 50MB をダウンロード）＋ wmsc.lcsc.com のライブデータ。公式 Open API にも任意で対応 | Basic を先に、次に在庫、次に価格の順で並べる。**LCSC 小売在庫と JLC 実装在庫は別物**と明記している。PCB 発注ツールも含み、`JLCPCB_ENABLE_ORDERS` で有効化する |
| [ititti-es/jlcparts-mcp](https://github.com/ititti-es/jlcparts-mcp) | 0 | 2026-11-16 | 表示なし | MCP | jlcparts ミラー（約 55 万件）＋ jlcpcb.com/parts 裏の非公式検索エンドポイント（1 リクエスト 1 部品、同時 4 件まで、1 回の呼び出しで 60 件まで） | 単位を理解するパラメトリック検索、`check_bom`（発注前の在庫確認）、`find_alternatives`。結果ごとに `stock_checked`（`live` か `mirror <日付>`）が付く。ライブ照会は `JLCPARTS_MCP_LIVE=0` で止められる |
| [shubhxho/jlcpcb-mcp](https://github.com/shubhxho/jlcpcb-mcp) | 2 | 2026-11-11 | MIT | Rust MCP（`cargo install --git …`、Rust 1.89 以上） | jlcpcb.com/parts の非公式公開エンドポイントにすべてライブで照会。カタログのダウンロードは不要 | Basic / Preferred / Extended の区分を返す。自前でレート制限する。「非公式エンドポイントは予告なく変わりうる」と明記 |
| [mageoch/JLCPCB-MCP-Server](https://github.com/mageoch/JLCPCB-MCP-Server) | 2 | 2026-10-05 | MIT | Python MCP（uv） | **JLCPCB 公式 API（`JLCPCB_APP_ID` / `KEY` / `SECRET` が必須）**。SQLite は 6 時間 / 24 時間のキャッシュとして使う | EasyEDA のシンボル・フットプリント・3D も取得できる。KiCAD-MCP-Server との併用を想定 |
| [hulryung/jlcpcb-skill-mcp](https://github.com/hulryung/jlcpcb-skill-mcp) | 4 | 2026-10-26 | 表示なし | Node MCP ＋ Claude Code スキル。`/plugin marketplace add hulryung/jlcpcb-skill-mcp` でプラグインとして入る | tscircuit の jlcsearch API | `.kicad_sch` と BOM CSV を解析して LCSC 番号を当てる。Basic > Preferred > Extended の優先順位、在庫に 5〜10 倍の余裕があるかの確認、数量に応じた価格で費用を計算する |
| [tscircuit/jlcsearch](https://github.com/tscircuit/jlcsearch) | 45 | 2026-12-10 | MIT | Web と JSON API（どの URL にも `.json` を付けるだけ） | 在庫ありの JLCPCB 部品 | 例：`curl https://jlcsearch.tscircuit.com/resistors/list.json?package=&resistance=1k` が lcsc、mfr、package、stock、price1 を返す。EasyEDA の生データ JSON をキャッシュするエンドポイント（`/api/easyeda_components/C…`）もある |
| [mixelpixx/KiCAD-MCP-Server](https://github.com/mixelpixx/KiCAD-MCP-Server) | 3939 | 2026-12-07 | MIT | KiCad 全般の MCP | JLCPCB 部品連携（「2.5M+ component catalog」、`download_jlcpcb_database`、`get_jlcpcb_part` は Open API の認証情報があればライブ在庫・価格を返す） | 汎用の KiCad MCP に JLCPCB 機能が付いた形。upstream の `source-db-v2` スキーマに対応済みと変更履歴にある |
| [claynicholson/copper-kicad-mcp](https://github.com/claynicholson/copper-kicad-mcp) | 150 | 2026-12-04 | MIT | KiCad 設計 MCP | LCSC / JLCPCB / EasyEDA を検索し、jlcsearch.tscircuit.com をフォールバックに使う | 部品インポートと、JLCPCB 用の Gerber・ドリル・BOM・配置ファイルの出力まで行う。「回路図を AI に描かせる」方向の大きなツール |
| [necobit/lcsc-linker](https://github.com/necobit/lcsc-linker) | 26 | 2026-04-27 | MIT | Python CLI / GUI | LCSC / JLCPCB を検索 | KiCad 9.0 の `.kicad_sch` を解析し、Value と Footprint から候補を出して、LCSC 番号と URL のフィールドを書き込む。「個人利用・教育目的向け」とされている |

そのほか、EasyEDA Pro 向けの MCP（[oaslananka/easyeda-mcp-pro](https://github.com/oaslananka/easyeda-mcp-pro) ★85、[biosshot/easyeda-copilot](https://github.com/biosshot/easyeda-copilot) ★241）も見つかったが、KiCad で設計するこのプロジェクトには関係しない。

### 推論
- 発注前の最終確認には、ititti-es の `check_bom` のように **JLCPCB の実装在庫をライブで確かめる**機能が重要である。LCSC 小売在庫（wmsc.lcsc.com）だけを見るツール（peterb154 など）では誤判定のおそれがある。Eyalm321 の README も、Basic 部品は LCSC 小売在庫が 0 でも JLC 側には大量にあることがあると書いている。
- 部品点数が少ない DIY アンプ（20W×2ch の Class-D）なら、MCP を入れずに CDFER の SQLite を直接 `sqlite3` で検索するのが最も堅実である。最後に jlcpcb.com の部品ページで目視確認すれば十分と考えられる。

### 残る疑問
- 各 MCP の安定性・利用者数はわからなかった（多くはスター数 1 桁で、Issue の状況は未確認）。
- KiCAD-MCP-Server の JLCPCB 機能の詳細（どの DB を使うか、認証なしで何ができるか）は README の一部しか確認していない。

## (b) オフライン DB（yaqwsx/jlcparts、CDFER、kicad-jlcpcb-tools の DB）はエージェントからの検索に向くか

### 要点
エージェントが `sqlite3` で直接検索するなら、**CDFER/jlcpcb-parts-database の SQLite（在庫 5 個以上に絞り約 1GB、FTS 索引つき、毎日更新）**か、同じリポジトリが出している **Basic / Preferred 部品だけの CSV（約 3MB）**が最も扱いやすい。元の yaqwsx/jlcparts は約 10GB の分割 ZIP で、取り回しが悪い。さらに jlcparts の在庫データは古いことがある（1 か月以上前のものが 63%）ので、発注直前にはライブで確認する必要がある。

### 出典つきの調査結果
- yaqwsx/jlcparts（★856、MIT、2026-12-14 に push）は、JLC の XLS などから作ったデータを静的サイト（GitHub Pages）で配っている。ブラウザの IndexedDB に取り込んで検索する仕組み。開発用には `cache.sqlite3` を取得し、`jlcparts buildtables` を実行する。最近 `cache-v2.sqlite3`（コンパクトなソース DB）が導入された — [README](https://github.com/yaqwsx/jlcparts)
- 元の DB は「10GB の分割 ZIP で、多くの zip ライブラリでは展開できない」。CDFER は毎日 6:00 UTC（yaqwsx の更新の 3 時間後）に、①Basic / Preferred の CSV（約 3MB）と ②在庫 5 個以上の SQLite（約 1GB、FTS 索引つき、VACUUM 済み）を生成し、GitHub Pages で配布している（`https://cdfer.github.io/jlcpcb-parts-database/jlcpcb-components.sqlite3` と `…/jlcpcb-components-basic-preferred.csv`） — [CDFER README](https://github.com/CDFER/jlcpcb-parts-database)（★68、MIT、2026-12-14 に push）
- jlcparts ミラーの鮮度について、ititti-es は 2026 年 11 月のスナップショットで「在庫ありの行のうち 2 週間以内に確認されたものは 4%、1 か月以上前のものが 63%」と報告している。ミラーにない部品も存在する — [ititti-es/jlcparts-mcp](https://github.com/ititti-es/jlcparts-mcp)。jlcparts から漏れている在庫部品を補う週次インデックス [elan/jlc-parts-supplement](https://github.com/elan/jlc-parts-supplement) は、すでにアーカイブ（archived=true）されている
- Bouni/kicad-jlcpcb-tools は独自の FTS5 部品 DB を毎日 5:00 に GitHub Actions で再構築している。ソースは jlcparts の cache.sqlite3 で、`db_build/jlcparts_db_convert.py` で変換し、365 日以上見えない部品は除く。配布元は `http://z2amiller.github.io/kicad-jlcpcb-tools` を基点にしている — [update_parts_database.yml](https://github.com/Bouni/kicad-jlcpcb-tools/blob/main/.github/workflows/update_parts_database.yml)
- そのほかのオフライン DB：[MistrKernnunos/lcsc-duckdb](https://github.com/MistrKernnunos/lcsc-duckdb)（★0、DuckDB を使い SI 単位の範囲で絞り込める）、[cs2dsb/lcsc-scrape.rs](https://github.com/cs2dsb/lcsc-scrape.rs)（★23、最終 push 2024-04-06 で放置状態）、[guitar24t/jlcpcb-parts-catalog](https://github.com/guitar24t/jlcpcb-parts-catalog)（★0）

### 推論
- Claude Code の使い方としては、まず CDFER の CSV（3MB）を取得して Basic 部品から当たりを付け、必要なら SQLite（1GB）で Extended を検索し、最後にライブで在庫を確認する、という流れが軽くて確実と考えられる。
- このコンテナでは `cdfer.github.io` に届かないため、許可リストへの追加が必要（このコンテナ固有の制約を参照）。

### 残る疑問
- CDFER の SQLite のテーブル構造（Basic / Extended の列名、価格の JSON 形式など）は README に書かれておらず、実際のファイルも取得できなかったため未確認。同梱の `sqlite-search.ipynb` を見れば確認できるはず。

## (c) LCSC 番号から KiCad 用のシンボル・フットプリント・3D モデルを取る（easyeda2kicad / JLC2KiCadLib など）

### 要点
**easyeda2kicad（uPesy）が事実上の標準**で、pip で入り、CLI で完結し、ヘッドレスでも使える。KiCad 6 以降に対応し、色付き 3D も取れる。JLC2KiCadLib は STEP と WRL を選べ、ライブラリ名や出力先の指定が細かい。どちらも EasyEDA のエンドポイント（easyeda.com / modules.easyeda.com）に依存しているため、このコンテナでは許可リストへの追加が必要。

### 出典つきの調査結果
- [uPesy/easyeda2kicad.py](https://github.com/uPesy/easyeda2kicad.py)：★1810、AGPL-3.0、最終 push 2026-04-08、PyPI 1.0.1（2026-04-06）。`pip install easyeda2kicad` で入る。使い方は `easyeda2kicad --full --lcsc_id=C2040`（`--symbol` / `--footprint` / `--3d` で個別に取得でき、複数の ID も渡せる。`--output` で出力先を指定、`--svg` でプレビュー）。「KiCad v6 and newer」に対応 — [README](https://github.com/uPesy/easyeda2kicad.py)
- [TousstNicolas/JLC2KiCad_lib](https://github.com/TousstNicolas/JLC2KiCad_lib)：★498、MIT、最終 push 2026-09-11、PyPI `JLC2KiCadLib` 1.3.2（2026-09-11）。オプションは `-dir`、`-symbol_lib`、`-footprint_lib`、`-models {STEP,WRL}`、`--skip_existing`、`-model_base_variable` — [README](https://github.com/TousstNicolas/JLC2KiCad_lib)
- [dsa-t/jlc-kicad-lib-loader](https://github.com/dsa-t/jlc-kicad-lib-loader)：★114、最終 push 2026-05-06。KiCad 8.0.7 以降向けの GUI プラグインで `.elibz` に保存する。暗号化されたデータの取り込みには `pycryptodome` が必要。PCM の ZIP から入れる形で、ヘッドレスには向かない — [README](https://github.com/dsa-t/jlc-kicad-lib-loader)
- そのほか：[rasmushauschild/easyeda2kicad_plugin](https://github.com/rasmushauschild/easyeda2kicad_plugin)（★58、2025-08）、[wokwi/easyeda2kicad](https://github.com/wokwi/easyeda2kicad)（★339、2023-12 以降更新なし。EasyEDA の「設計」を変換するもので部品用ではない）、[oMatheus13/kiflux](https://github.com/oMatheus13/kiflux)（★11、CLI）、[BiggiePete/easyeda2kicad.rs](https://github.com/BiggiePete/easyeda2kicad.rs)（★4、Rust）

### 推論
- 表面実装部品は「メーカー推奨のフットプリントに従う」方針なので、まず KiCad 標準ライブラリのフットプリントを使うのがよい。easyeda2kicad は、標準ライブラリにない部品（アンプ IC 固有のパッケージやコネクタ）を取るときの補助にとどめるのが安全。EasyEDA 由来のフットプリントは寸法をデータシートと突き合わせる必要がある。
- AGPL-3.0 は生成されたライブラリ自体には通常及ばないと考えられる（ツールを使うだけの場合）。

### 残る疑問
- KiCad 9 で生成ファイルに互換性の問題がないかは、README には「v6 and newer」としか書かれておらず、個別の検証報告は見つからなかった。

## (d) KiCad から JLCPCB 形式の BOM/CPL を作るツール（ヘッドレスで動くか、KiCad 8/9 対応か）

### 要点
ヘッドレス（CLI）で回転補正つきの BOM/CPL まで出せるのは **KiBot** と **Fabrication-Toolkit の CLI（`python3 -m plugins.cli -p board.kicad_pcb`）**。Bouni/kicad-jlcpcb-tools は機能が最も多く（★2190、部品 DB の検索・割り当て、回転補正マネージャー）、KiCad 10 にも対応しているが、**GUI プラグイン前提**で、standalone モードは開発中である。JLCKicadTools は開発終了を表明し、Fabrication-Toolkit への移行を勧めている。

### 出典つきの調査結果
- [Bouni/kicad-jlcpcb-tools](https://github.com/Bouni/kicad-jlcpcb-tools)：★2190、MIT、2026-12-13 に push、KiCad の PCM で入る。`jlcpcb/production_files/` に `BOM-<project>.csv`、`CPL-<project>.csv`、`GERBER-<project>.zip` を出す。CPL の Mid X / Mid Y は「はんだ付けするパッドの外接矩形の中心」。回転補正は matthewlai のデータを採用し、Rotation manager で管理する。KiCad 10 のデザインバリアントに対応。「Standalone mode is under development」で、基板データはスタブ（ヘッドレスでは実用にならない） — [README](https://github.com/Bouni/kicad-jlcpcb-tools)
- [bennymeg/Fabrication-Toolkit](https://github.com/bennymeg/Fabrication-Toolkit)：★720、Apache-2.0、最終 push 2026-09-29。KiCad 6 以降の公式 PCM で配布。**CLI があり**（`python3 -m plugins.cli -p /myProject/myBoard.kicad_pcb`、`--autoTranslate`（位置・回転の自動補正）、`--excludeDNP`、`--autoFill` など）、ジョブセットでは `python -m "${KICAD9_3RD_PARTY}plugins/com_github_bennymeg_JLC-Plugin-for-KiCad.cli"` として呼べる。回転は `rotations.cf` で補正し、例外は部品のフィールド `FT Rotation Offset` / `FT Position Offset` で指定する — [README](https://github.com/bennymeg/Fabrication-Toolkit)
- KiBot：PyPI `kibot` 1.9.1（2026-07-28）。サンプルの `JLCPCB.kibot.yaml` は、Gerber（Protel 拡張子）、ドリル（PTH と NPTH を分ける）、position（CSV、`variant: rotated`、`pre_transform: _rot_footprint`、列名は Designator / Mid X / Mid Y / Rotation / Layer）、BOM（Comment / Designator / Footprint / `LCSC Part #`、`LCSC#` が `^C\d+` に一致する部品だけを出すフィルター）を ZIP にまとめる — [docs/samples/JLCPCB.kibot.yaml](https://github.com/INTI-CMNB/KiBot/blob/master/docs/samples/JLCPCB.kibot.yaml)。KiCad 9 は 1.8.3 で暫定対応、1.9.0 で KiCad 9.0.1 の API 変更に対応。内部フィルター `_rot_footprint_jlcpcb` で裏面の回転を補正（`mirror_bottom`）し、フィールド単位の補正（`rot_fields` / `offset_fields`）にも対応 — [KiBot Changelog v1.9.1](https://kibot.readthedocs.io/en/v1.9.1/Changelog.html)、[Notes about the position file](https://kibot.readthedocs.io/en/latest/notes_position.html)（いずれも検索結果の抜粋から。readthedocs はこのセッションから直接は取得できず）
- [matthewlai/JLCKicadTools](https://github.com/matthewlai/JLCKicadTools)：★354、GPL-3.0、最終 push 2025-05-01。「This tool is no longer maintained. Please use the Fabrication-Toolkit」。KiCad 5〜7 で検証されていた — [README](https://github.com/matthewlai/JLCKicadTools)
- [wokwi/kicad-jlcpcb-bom-plugin](https://github.com/wokwi/kicad-jlcpcb-bom-plugin)：★205、2023-04 以降更新なし（実質放置）。[prrvchr/KiCad-BOM-CPL-Plugin](https://github.com/prrvchr/KiCad-BOM-CPL-Plugin)：★7、MPL-2.0、2026-09。[fpoussin/pcb2jlc](https://github.com/fpoussin/pcb2jlc)：★7、2025-08
- Bouni の Issue で、KiCad 8 で回転がすべてずれるという報告がある — [Issue #456](https://www.github.com/Bouni/kicad-jlcpcb-tools/issues/456)（検索結果の抜粋から）

### 推論
- 「ユーザーが KiCad の GUI で作業し、Claude はレビューする」という役割分担なら、ユーザーは Bouni のプラグインで部品の割り当てと出力を行い、Claude は出力された CPL/BOM の CSV を読んで、LCSC 番号の欠け、裏面の部品、回転を確認する、という形が最も現実的。
- Claude がヘッドレスで出力まで行う場合は、コンテナに KiCad 9 の `kicad-cli` と pcbnew の Python を入れたうえで、KiBot か Fabrication-Toolkit の CLI を使う。KiCad 本体の `kicad-cli pcb export pos` / `kicad-cli sch export bom` でも作れるが、JLC 形式への列名変換と回転補正は自分で書く必要がある（この点は KiCad の公式ドキュメントでは未確認。一般知識による推論）。
- どのツールでも回転補正は完璧ではない。**JLCPCB の発注画面で部品の配置プレビューを目視確認することが必須**で、各 README も例外は手動で補正する前提で書かれている。

### 残る疑問
- KiBot の GitHub リポジトリ（INTI-CMNB/KiBot）は、検索 API でスター数・最終 push 日が取れなかった。raw ファイルは取得できた。
- Fabrication-Toolkit の README には KiCad 8/9 で動作確認したとは明記されていない（`KICAD9_3RD_PARTY` の例があるので KiCad 9 で使われていることは推測できる）。
- kicad-cli だけで済ませるスクリプトの代表的なリポジトリは特定できなかった。

## (e) JLCPCB / LCSC のエンドポイントは安定しているか（レート制限・利用規約）

### 要点
公式に利用が認められているのは **JLCPCB Open API（api.jlcpcb.com）だけ**で、申請して審査を通る必要がある（基準は非公開）。ほとんどの MCP は、jlcpcb.com/parts の裏にある非公式・未文書化の検索エンドポイントや `wmsc.lcsc.com` を使っていて、仕様が変わると壊れる。各作者も自前でレートを抑えるよう求めている。

### 出典つきの調査結果
- JLCPCB の公式 API は、開発者ポータルでアカウントを作り無料の API アクセスを申請する形で、Components API は「real-time pricing, inventory data, and component specifications」を提供する — [api.jlcpcb.com](https://api.jlcpcb.com/)、[JLCPCB help: online API available now](https://jlcpcb.com/help/article/jlcpcb-online-api-available-now)（検索結果の要約から。承認基準は非公開）
- Eyalm321 は「Apply for access at https://api.jlcpcb.com (approval is based on your order history)」、認証は HMAC-SHA256 署名と書いている — [Eyalm321/jlcpcb-mcp](https://github.com/Eyalm321/jlcpcb-mcp)。注文履歴に基づくという点は第三者による記述
- shubhxho は「The public JLCPCB/LCSC endpoints are undocumented」「Be polite: the server rate-limits itself」とし、公式 API の署名方式は「hasn't been verified against live credentials」としている — [shubhxho/jlcpcb-mcp](https://github.com/shubhxho/jlcpcb-mcp)
- ititti-es はライブ照会を、1 リクエスト 1 部品、同時 4 件まで、1 回の呼び出しで 60 件までに制限している — [ititti-es/jlcparts-mcp](https://github.com/ititti-es/jlcparts-mcp)
- jlcsearch の EasyEDA プロキシは、取得済みのデータを 90 日キャッシュし、見つからなかった結果も 6 時間キャッシュする（EasyEDA への負荷を抑える設計） — [tscircuit/jlcsearch](https://github.com/tscircuit/jlcsearch)
- このセッションでの実測：jlcpcb.com、wmsc.lcsc.com、easyeda.com、jlcsearch.tscircuit.com はプロキシ設定により接続が拒否された。これはエンドポイント自体の問題ではなく、このコンテナの許可リストの問題（上記「このコンテナ固有の重要な制約」を参照）

### 推論
- 発注期限（12/18）までの短期間なら、非公式エンドポイントが急に壊れる可能性は低いと考えられる。ただし壊れたときの代わりとして、jlcpcb.com の部品ページを人が見て確認できるようにしておくべき。
- 公式 API は審査が必要なので、この個人プロジェクトの期限内に使える見込みは低い。

### 残る疑問
- JLCPCB / LCSC の利用規約がスクレイピングや自動照会を明示的に禁じているかどうかは確認できなかった（規約本文は未取得）。
- 公式 Open API の審査にかかる期間とレート制限の数値は見つからなかった。
