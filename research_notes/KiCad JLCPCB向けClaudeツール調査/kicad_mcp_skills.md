# KiCad 向け MCP サーバー / Claude Code スキル・プラグイン調査（2026-12-14 時点）

調査方法：GitHub REST の search API（`gh api search/repositories`, `search/issues`）、raw.githubusercontent.com の README、PyPI JSON API、Web 検索。
★数・最終 push 日はすべて 2026-12-14 の GitHub search API 値。`repos/{owner}/{repo}` エンドポイントはこのセッションでは 403 だったため、メタデータは検索 API から取得した。
共通の出典表記：各リポジトリの README（`https://github.com/<owner>/<repo>`）。

## 1. KiCad 向け MCP サーバーには何があり、活動量と機能はどう違うか

### Takeaway
最大手は mixelpixx/KiCAD-MCP-Server（★3.9k、MIT、KiCad 9/10、263 ツール、活発）。lamaalrajih/kicad-mcp（★543）は最終 push が 2025-10 で事実上停滞している。クラウド Linux コンテナで「GUI なし・読む/検査する」用途に一番向くのは、kicad-cli と S 式パーサーで動く読み取り寄りのサーバー（Seeed-Studio、oaslananka/kicad-mcp-pro の read-only プロファイル）。IPC API 系（kicad-pilot、Netlist-Studio、mixelpixx の IPC バックエンド）は起動中の KiCad GUI が必須なので、ヘッドレスでは使えない。

### Cited Findings
**比較表（★/最終push/ライセンス/対応 KiCad/導入/主機能/ヘッドレス Linux 可否）**

| リポジトリ | ★ | 最終push | ライセンス | KiCad | 導入 | 主な機能・特徴 | ヘッドレス Linux |
|---|---|---|---|---|---|---|---|
| [mixelpixx/KiCAD-MCP-Server](https://github.com/mixelpixx/KiCAD-MCP-Server) | 3939 | 2026-12-07 | MIT | 9, 10 | clone（`stable` ブランチ）＋ `setup-linux.sh`、pip requirements | 263 ツール／21 カテゴリ。回路図 65 ツール、PCB 配置・配線、オートルート、ERC/DRC、フットプリント／シンボル自作、JLCPCB 出力。`KICAD_MCP_OPERATING_MODE=readonly`、`KICAD_MCP_TOOLBOXES=core`（37 ツールに絞る） | SWIG `pcbnew` 経由なら可（KiCad 9+ の Python が必要）。IPC バックエンドは実験的で GUI 必須 |
| [lamaalrajih/kicad-mcp](https://github.com/lamaalrajih/kicad-mcp) | 543 | 2025-10-17 | MIT | 9+ | clone ＋ `make install`（uv） | プロジェクト一覧、ネットリスト抽出、BOM、kicad-cli による DRC、サムネイル、回路パターン認識。主に読み取り・分析 | ほぼ可（kicad-cli が必要）。**停滞** |
| [oaslananka/kicad-mcp-pro](https://github.com/oaslananka/kicad-mcp-pro) | 301 | 2026-12-14 | AGPL-3.0 | 10 主体（11 移行ドキュメントあり） | `uv tool install kicad-mcp-pro` / `uvx` / `npx` | 既定は read-only のレビュー 25 ツール。`build`/`release` プロファイルで編集と製造出力。DFM、JLCPCB カタログによる部品調達、SI/PI/EMC の簡易見積もり（README 自身が「精度 5〜10% 程度の一次見積もり」と明記）。テレメトリは既定でオフ | ERC/DRC/出力は KiCad 本体のエンジンを使うので kicad-cli が必要 |
| [Seeed-Studio/kicad-mcp-server](https://github.com/Seeed-Studio/kicad-mcp-server) | 247 | 2026-10-22 | 表記なし | 8+（9/10 推奨） | `pip install -e .`（KiCad 付属 Python 推奨） | 回路図の部品・ネット一覧、ピン単位の接続追跡、kicad-cli による ERC/DRC/ネットリスト（README に「headless, CI friendly」）、PCB 解析、ガーバー出力 | 可（kicad-cli 必須。pcbnew がないと PCB 解析は限定的）。**LICENSE ファイルなし** |
| [claynicholson/copper-kicad-mcp](https://github.com/claynicholson/copper-kicad-mcp) | 150 | 2026-12-04 | MIT | 10 のみ | `npx -y copper-kicad`、Claude Code プラグイン、.mcpb | 回路図、LCSC 部品、PCB 配置・配線、ERC/DRC、レンダー、JLCPCB 製造ファイル | KiCad 10 本体が必要。KiCad 9 は不可 |
| [blwfish/kicad-mcp](https://github.com/blwfish/kicad-mcp) | 34 | 2026-12-14 | MIT | 不明 | エージェント向けの AGENT-INSTALL.md に従う | 18 ツール（説明文には「71 tools」とあり食い違い）。回路図から FreeRouting による自動配線まで | 不明 |
| [Ssbullock/kicad-pilot](https://github.com/Ssbullock/kicad-pilot) | 68 | 2026-12-14 | MIT | 9, 10 | IPC API を有効化した KiCad ＋ プラグイン | 99 ツール。IPC 経由で RAM 上の基板をライブ編集（ディスクは上書きしない）、KiCad 内に AI Chat パネル | **不可**（GUI の IPC 必須） |
| [Netlist-Studio/kicad-mcp](https://github.com/Netlist-Studio/kicad-mcp) | 22 | 2026-02-25 | MIT | 9 | `uv sync` | IPC API 制御。README 自身が「Experimental — use at your own risk」 | 不可 |
| [Finerestaurant/kicad-mcp-python](https://github.com/Finerestaurant/kicad-mcp-python) | 41 | 2025-07-15 | 表記なし | 9（IPC） | — | 公式 IPC API で PCB を操作 | 不可。**停滞** |
| [Huaqiu-Electronics/kicad-mcp](https://github.com/Huaqiu-Electronics/kicad-mcp) | 27 | 2026-04-20 | MIT | 不明 | — | 説明文なし | 不明 |
| [belaszalontai/kipilot-mcp](https://github.com/belaszalontai/kipilot-mcp) | 25 | 2026-10-29 | Apache-2.0 | 不明 | — | 回路図・PCB のエージェント操作 | 不明 |
| [circuit-synth/mcp-kicad-sch-api](https://github.com/circuit-synth/mcp-kicad-sch-api) | 22 | 2025-08-20 | MIT | 7/8 | — | kicad-sch-api を使った回路図操作 | 可（KiCad 不要）。**停滞** |
| [biosshot/kicad-copilot](https://github.com/biosshot/kicad-copilot) | 52 | 2026-12-02 | MIT | 不明 | — | 回路図生成、PCB 配置、局所配線 | 不明 |
| [2AMLogic/kicad-tools](https://github.com/2AMLogic/kicad-tools)（`kicad-tools[mcp]`） | 82 | 2026-12-14 | MIT | — | `pip install "kicad-tools[mcp]"`（PyPI 0.30.0） | ヘッドレス CLI `kct`、ファイル単位の MCP、C++ ルーター、`kct` スキル同梱。ERC は kicad-cli が必要 | 可 |
| [salitronic/eda-agent](https://github.com/salitronic/eda-agent) | 482 | 2026-12-13 | Apache-2.0 | Altium 主体（KiCad は副次的） | — | ライブセッションを操作 | GUI 必須 |
| [mixelpixx/Konnect](https://github.com/mixelpixx/Konnect) → [Orchis-ai-LLC/Konnect-EDA](https://github.com/Orchis-ai-LLC/Konnect-EDA) | 1468 / 282 | 2026-11-02（archived）/ 2026-12-07 | AGPL（旧）→ クローズド | 10 | KiCad 10 ネイティブプラグイン（Rust） | 228 ツール。IPC と kicad-cli、JLCPCB 部品・製造出力。個人・ホビー利用は無料、企業は 1.0 以降有償 | GUI 前提 |
| [Copperpour/Copperpour](https://github.com/Copperpour/Copperpour) | 75 | 2026-12-14 | AGPL-3.0 | 10 | — | AI 支援の回路図・PCB 設計 | 不明 |

- mixelpixx v2.8.3 で Linux セットアップスクリプトとツールボックス（`core` で 37 ツール）が入り、v2.9.0 で `readonly` / `manufacturing` の動作モードが入った。前提条件は「KiCAD 9.0 or higher」で、Linux（Ubuntu 22.04+）が「Primary platform, fully tested」とされている — [README](https://github.com/mixelpixx/KiCAD-MCP-Server)
- mixelpixx の動作経路は「KiCad's Python API (SWIG), with an experimental IPC backend」 — [README の比較表](https://github.com/mixelpixx/KiCAD-MCP-Server)
- lamaalrajih の open issue には「Missing requirements.txt file referenced in documentation」（#44, 2026-01）、「MCP tools bypass the project's own PathValidator」という脆弱性報告（#57, 2026-05）、pip パッケージ化の要望（#10）などがあり、どれも未対応のまま — [GitHub issues 検索](https://github.com/lamaalrajih/kicad-mcp/issues)

### Inferences
- この案件（ユーザーが GUI で設計し、Claude はクラウドのコンテナでレビューする）に向くのは、mixelpixx を `readonly` モードで使うか、oaslananka の既定 read-only プロファイルか、Seeed-Studio。どれもコンテナに kicad-cli が必要。編集系ツールはユーザーの GUI 作業と衝突しやすいので使わないほうが安全。
- コピー型の MCP（copper、Konnect-EDA）は KiCad 10 前提。ユーザーの KiCad が 8/9 なら対象外。

### Gaps
- blwfish、Huaqiu、kipilot、kicad-copilot、Copperpour の対応 KiCad バージョンと実用性は README を詳しく読めておらず、未確認。
- 各 MCP をこのコンテナで実際に起動・動作確認はしていない。

## 2. KiCad / PCB 設計 / 回路図レビュー向けの Claude Code スキル（SKILL.md）・プラグインはあるか

### Takeaway
ある。しかも豊富にある。決定版は aklofas/kicad-happy（★2059、MIT、`/plugin marketplace add` で導入、純 Python・KiCad 不要、KiCad 5〜10 の解析に対応）。ホビー＋JLCPCB に特化したものとして jvanderberg/kicad-skills（KiCad 9/10）と John-owo/pcb-agent-workflow（KiCad 10＋JLC 発注、繁体中文）がある。

### Cited Findings
| リポジトリ | ★ | 最終push | ライセンス | 内容 | 導入 |
|---|---|---|---|---|---|
| [aklofas/kicad-happy](https://github.com/aklofas/kicad-happy) | 2059 | 2026-12-14 | MIT | 11 スキル（kicad, spice, emc, datasheets, bom, digikey, mouser, lcsc, element14, jlcpcb, pcbway）。回路図・PCB・ガーバーを解析し、電源ツリー、帰還分圧からの出力電圧計算、RC フィルタの fc、ESD 監査などを行う。v3.0.2 | `/plugin marketplace add aklofas/kicad-happy` → `/plugin install kicad-happy@kicad-happy` |
| [jvanderberg/kicad-skills](https://github.com/jvanderberg/kicad-skills) | 8 | 2026-11-02 | MIT | ホビー・少量の JLCPCB 基板向け。kicad-new-board / kicad-pcb-workflow / kicad-board-review / pcb-power-supply / pcb-part-selection。`check.sh`（コピー上で DRC＋ERC を実行し差分を出す）、`netspec.py`（意図したネットリストとの照合）、`fpcheck.py`（フットプリントとパッケージ・シンボルの整合）、`partfields.py`（LCSC/MPN フィールドの整合）、`bom_check.py`（地域在庫）、`kicad_locks.py`（GUI が開いているか検出） | `/plugin marketplace add jvanderberg/kicad-skills` |
| [John-owo/pcb-agent-workflow](https://github.com/John-owo/pcb-agent-workflow) | 86 | 2026-12-04 | MIT | KiCad 10＋JLCPCB の実運用フロー。jlc-support、jlc-production-review（工場の生産稿と元ガーバーの比較）、readable-schematic-layout、kicad-enclosure-step。解析は kicad-happy に依存 | `/plugin marketplace add John-owo/pcb-agent-workflow` |
| [daishuge/pcb-skill](https://github.com/daishuge/pcb-skill) | 200 | 2026-12-14 | MIT | アイデアから製造可能な PCB まで（概念、回路図、調達、レイアウト、検証） | — |
| [Keitark/pcba-design-skills](https://github.com/Keitark/pcba-design-skills) | 84 | 2026-09-22 | MIT | 製品企画、回路レビュー、回路図の可読化 | — |
| [hminhphi/kicad-pcb-workflow](https://github.com/hminhphi/kicad-pcb-workflow) | 36 | 2026-11-28 | MIT | KiCad MCP と組み合わせて使うスキル | — |
| [BeckhamLabsLLC/kicad-jlcpcb](https://github.com/BeckhamLabsLLC/kicad-jlcpcb) | 27 | 2026-11-03 | MIT | プラグイン＋MCP。LCSC Basic 品を優先して選定、EasyEDA からピンマップ取得、ERC は kicad-cli。KiCad 8.0〜10.x。自動配線はせず EasyEDA に任せる（README に「Freerouting 2.1.0's CLI is buggy」）。PyPI 配布なし | Claude Code marketplace |
| [SPREsxm/claude-pcb-designer](https://github.com/SPREsxm/claude-pcb-designer) | 30 | 2026-09-13 | MIT | 設計レビュー、計算、DFM | — |
| [ctresb/hardware-design-toolkit](https://github.com/ctresb/hardware-design-toolkit) | 28 | 2026-11-08 | MIT | アイデアから設計まで | — |
| [atillaertas1/tamga-pcb](https://github.com/atillaertas1/tamga-pcb) | 7 | 2026-12-05 | MIT | 回路→DRC クリーンな KiCad 基板と JLCPCB 製造ファイル | — |
| [hulryung/jlcpcb-skill-mcp](https://github.com/hulryung/jlcpcb-skill-mcp) | 4 | 2026-10-26 | なし | JLCPCB/LCSC の部品提案、KiCad BOM 解析 | — |
| [Roboworks-Automation/Kstack](https://github.com/Roboworks-Automation/Kstack) | 3 | 2026-04-18 | MIT | KiCad スキル | — |

- kicad-happy の解析スクリプトは「pure Python 3.10+ with zero required dependencies. No pip install, no Docker, no KiCad installation needed」。SPICE は ngspice/LTspice/Xyce がある場合だけ実行する — [README](https://github.com/aklofas/kicad-happy)
- kicad-happy の README は、`/plugin update` が新版を検出しないことがある既知の Claude Code の問題に触れ（[anthropics/claude-code#36317](https://github.com/anthropics/claude-code/issues/36317)）、キャッシュ削除と再追加で回避するよう案内している — [README](https://github.com/aklofas/kicad-happy)
- jvanderberg の動作要件は「KiCad 9 or 10（kicad-cli、および boarddump.py 用に pcbnew 入りの KiCad 付属 Python）」。在庫チェックは JLCPCB の international ライブラリだけを読む — [README](https://github.com/jvanderberg/kicad-skills)
- 部品検索の MCP：[Averyy/pcbparts-mcp](https://github.com/Averyy/pcbparts-mcp)（★167、MIT、ホスト版 `https://pcbparts.dev/mcp`。JLCPCB 65 万点以上の在庫品をパラメトリック検索、Mouser/DigiKey の在庫・価格、SamacSys の KiCad シンボル・フットプリント）、[nvsofts/jlcpcb-parts-mcp](https://github.com/nvsofts/jlcpcb-parts-mcp)（★33、GPL-3.0、日本語、yaqwsx/jlcparts の SQLite を使う。最終 push 2025-04 で停滞）

### Inferences
- この案件の役割分担（Claude＝レビュー・BOM・ライブラリ）には、kicad-happy（レビュー、KiCad 不要）と jvanderberg/kicad-skills（JLCPCB 前提のチェック群）の組み合わせが合う。jvanderberg は★が少なく、作者 1 人のプロジェクトとしてのリスクがある。
- ホスト版 pcbparts MCP はコンテナにインストールが要らない。ただし、ネットワーク許可リストに `pcbparts.dev` を追加する必要がある可能性が高い。

### Gaps
- 各スキルを実際に動かしての品質比較はしていない。kicad-happy の解析が D 級アンプ（TPA3116 などのトポロジー）をどこまで認識できるかは不明。

## 3. シンボル・フットプリント（.kicad_sym / .kicad_mod）を作成・検証できるツールは何か

### Takeaway
LCSC 部品から KiCad ライブラリを生成するなら easyeda2kicad（★1810）か JLC2KiCad_lib（★498）。データシートから記号を作るなら kipart＋devbisme/datasheet-to-symbol-lib スキル。S 式の読み書きは kiutils と kicad-skip が定番だが、どちらも 2024 年から更新がない。新しめの代替は kicad-sch-api と kicad-tools。公式の `kicad-python`（IPC バインディング）は GUI 起動中しか使えないので、ライブラリ生成には向かない。

### Cited Findings
| ツール | ★ | 最終push | ライセンス | PyPI 最新 | 用途・備考 |
|---|---|---|---|---|---|
| [uPesy/easyeda2kicad.py](https://github.com/uPesy/easyeda2kicad.py) | 1810 | 2026-04-08 | AGPL-3.0 | 1.0.1 | LCSC 番号からシンボル・フットプリント・3D モデルを生成 |
| [TousstNicolas/JLC2KiCad_lib](https://github.com/TousstNicolas/JLC2KiCad_lib) | 498 | 2026-09-11 | MIT | JLC2KiCadLib 1.3.2 | 同上（シンボル・フットプリント・3D） |
| [CDFER/JLCPCB-Kicad-Library](https://github.com/CDFER/JLCPCB-Kicad-Library) | 636 | 2026-09-21 | MIT | — | JLCPCB Basic 部品のシンボル・フットプリント・3D 集 |
| [Bouni/kicad-jlcpcb-tools](https://github.com/Bouni/kicad-jlcpcb-tools) | 2190 | 2026-12-13 | MIT | — | KiCad 内プラグイン（GUI）。LCSC 番号の割当と BOM/CPL 生成 |
| [devbisme/kipart](https://github.com/devbisme/kipart) ＋ [datasheet-to-symbol-lib](https://github.com/devbisme/datasheet-to-symbol-lib) | —/9 | —/2026-09-03 | —/なし | kipart 2.8.0 | `pip install 'kipart[mcp]'` → `claude mcp add -s user kipart -- kipart-mcp`。データシート PDF → JPD（JSON）→ `.kicad_sym`。`verify_jpd.py` でピン数・重複・型を検査 |
| [mvnmgrx/kiutils](https://github.com/mvnmgrx/kiutils) | 131 | 2024-07-10 | GPL-3.0 | 1.4.8 | KiCad 6.0 以降の全ファイル形式に対応する dataclass パーサー。**2024 年以降更新なし** |
| [psychogenic/kicad-skip](https://github.com/psychogenic/kicad-skip) | 230 | 2024-05-26 | LGPL-2.1 | 0.2.5 | KiCad 7+ の回路図・ネットリスト・PCB の S 式操作。**2024 年以降更新なし** |
| [circuit-synth/kicad-sch-api](https://github.com/circuit-synth/kicad-sch-api) | 58 | 2025-12-05 | MIT | 0.5.6 | 回路図の読み書き。KiCad のフォーマットをバイト単位で保持する。KiCad 不要。README は「opens in KiCAD 7/8」と記載 |
| [2AMLogic/kicad-tools](https://github.com/2AMLogic/kicad-tools) | 82 | 2026-12-14 | MIT | 0.30.0 | ヘッドレス CLI＋Python API、MCP、スキル |
| [devbisme/skidl](https://github.com/devbisme/skidl) | 1758 | 2026-11-09 | MIT | — | Python で回路を記述しネットリストを生成 |
| [yaqwsx/KiKit](https://github.com/yaqwsx/KiKit) | 2087 | 2026-11-08 | MIT | — | パネル化・製造出力の自動化（pcbnew 必須） |
| 公式 `kicad-python`（IPC） | — | — | — | 0.9.3 | KiCad API の Python バインディング（[PyPI](https://pypi.org/project/kicad-python/)） |

- 公式の add-on 開発者ガイドによると、KiCad 9/10 の IPC API は起動中の KiCad GUI との通信にしか対応していない。プロット・ファイル出力にも未対応で、それは KiCad 11 以降の予定 — [KiCad dev docs: For Add-on Developers](https://dev-docs.kicad.org/en/apis-and-binding/ipc-api/for-addon-developers/)
- SWIG の `pcbnew` バインディングは KiCad 9 で非推奨となり、削除は KiCad 11.0 の予定（当初は 10 の予定だった） — [KiCad dev docs: PCB Python Bindings](https://dev-docs.kicad.org/en/apis-and-binding/pcbnew/)；[devlist スレッド](https://groups.google.com/a/kicad.org/g/devlist/c/3e8OU0FiEHc)
- devlist では、回路図エディター（Eeschema）向けの API は KiCad 10 には間に合わないと回答されている — [devlist](https://groups.google.com/a/kicad.org/g/devlist/c/3e8OU0FiEHc)
- Seeed の README も「KiCad has no Python API for schematic editing」として、回路図編集を S 式の手作業操作で行っている — [README](https://github.com/Seeed-Studio/kicad-mcp-server)

### Inferences
- このプロジェクトの「KiCad ライブラリ作成」は、JLCPCB の部品なら easyeda2kicad か JLC2KiCad_lib で生成し、kicad-cli の `sym upgrade` / `fp upgrade` で KiCad 9 形式へ正規化する流れが現実的。KiCad 標準ライブラリにある部品（抵抗、コンデンサなど）は自作しない。
- kiutils と kicad-skip は KiCad 9 の新しいトークンへの追従が保証されていない。生成物は必ず kicad-cli で読み込み検証すべき。

### Gaps
- kiutils と kicad-skip が KiCad 9/10 のファイル形式で動くかは、公式に保証された情報が見つからなかった。
- easyeda2kicad の出力形式（KiCad 6 形式か）と KiCad 9 の互換性は未検証。

## 4. 既知の制約・バグ（特にクラウドのヘッドレス Linux）

### Takeaway
最大の制約は環境側にある。このコンテナ（Ubuntu 24.04）で apt から入る KiCad は 7.0.11 だけで、KiCad 9 の公式 PPA（launchpad）はネットワークで拒否された。KiCad 9 形式のファイルを kicad-cli で ERC/DRC するには別の入手経路が要る。入手できなければ、kicad-happy のような KiCad 不要の解析器に頼ることになる。

### Cited Findings
- このコンテナで確認した事実：`apt-cache policy kicad` の候補は `7.0.11+dfsg-1build4` だけで、`kicad-cli` は未インストール。`api.launchpad.net` への接続はプロキシが 403 で拒否した。PyPI からのダウンロードはできた（kicad_skip の wheel を取得できた）。
- KiCad 7 の kicad-cli では KiCad 8/9 形式のファイルを開けない可能性が高い（推論。下の Inferences 参照）。
- mixelpixx の open issue（全 8 件）の例：#676「IPC add_board_text reports success but creates zero-size text」、#634「connect_to_net leaves a sub-sheet pin isolated when the net is named by power symbols」、#671「KiCad11」、#672「File-format headers: derive them from the running KiCad instead of pinned constants」（ファイル形式バージョンを定数で固定していることが課題になっている）、#407「Tool parameters that are declared but never read」 — [issues](https://github.com/mixelpixx/KiCAD-MCP-Server/issues)
- mixelpixx v2.8.0 では、KiCad 10 専用の属性を KiCad 8/9 の回路図に書き込んでしまう問題（#351）を修正している — [README の変更履歴](https://github.com/mixelpixx/KiCAD-MCP-Server)
- Seeed の既知の制約：配線の接続が電気的に正しく成立しないことがある、見た目の整列は簡素、変更を見るには KiCad の再起動が必要。推奨は「Use KiCad GUI for design work. Use this MCP server for analysis, validation」 — [README](https://github.com/Seeed-Studio/kicad-mcp-server)
- kicad-sch-api の既知の制約：グローバルラベルの接続が未実装、ERC は部分実装 — [README](https://github.com/circuit-synth/kicad-sch-api)
- jvanderberg は、kicad-cli が古いロックファイルを残す問題に触れ、`kicad_locks.py --clean` で対処している — [README](https://github.com/jvanderberg/kicad-skills)
- IPC API を CI（ヘッドレス）で使うには工夫が要る。外部記事に手順がある — [adamws: Using the new KiCad IPC API in a CI environment](https://adamws.github.io/using-the-new-kicad-ipc-api-in-a-ci-environment)（中身は未読）

### Inferences
- ユーザーが GUI で編集中のファイルを MCP が書き換えると競合する。Claude 側は読み取りとレビュー、生成するのは別ファイル（ライブラリなど）に限るのが安全。CLAUDE.md の役割分担とも一致する。
- KiCad 9 形式を Claude 側で ERC/DRC 検証したいなら、KiCad 9 の kicad-cli を入手する必要がある。候補は公式 Docker イメージ、Flatpak、AppImage などだが、ネットワーク許可の追加が必要になる可能性がある（未検証）。
- KiCad 7 の kicad-cli では KiCad 8/9 形式を読めないと推測される（KiCad は新しい形式の後方読み込みをサポートしないため）。ただし今回は実機で確認していない。

### Gaps
- KiCad 9 の kicad-cli をこのコンテナに導入する手段（Docker Hub の `kicad/kicad` イメージ、Flatpak、AppImage、Debian backports）が許可されたホストから取得できるかは試していない。
- KiCad 10 の正式リリース日は一次情報で確認できなかった。ただし多数のリポジトリが KiCad 10.0.x（例：mixelpixx #590「KiCad 10.0.8」）を前提にしており、2026 年中にリリース済みとみられる。ユーザーが KiCad 8/9/10 のどれを使うか確定させる必要がある。
