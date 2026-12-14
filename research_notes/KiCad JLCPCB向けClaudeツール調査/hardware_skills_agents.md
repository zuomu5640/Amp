# エレクトロニクス／ハードウェア／オーディオアンプ設計向けの汎用 Claude Code スキル・サブエージェント・MCP 調査

調査日：2026-12-14。スター数・最終 push 日は GitHub Search API（`gh api search/repositories`）の同日時点の値。README は raw.githubusercontent.com から取得した（この環境では `gh api repos/...` が 403 で使えなかったため、コミット履歴・Issue の中身までは見ていない）。「最終 push」はデフォルト以外のブランチへの push も含むので、最終コミット日の近似値として扱う。
想定ケース：TI の TPA3116D2 / TPA3118 / TPA3255 クラスの Class-D、DC24V、USB DAC からの 4.4mm バランス入力、YAMAHA NS-B210。KiCad ファイル操作に特化したツール（KiCad MCP 群）は別の担当が調べているので、ここでは名前を挙げる程度にとどめる。

## 1. ハードウェア／エレクトロニクス向けの Claude スキル・エージェント・MCP には何があるか

### Takeaway
2026 年に入ってから数が急に増えた。中心は次の 4 系統。(a) PCB 設計全体の「ゲート付き」ワークフロースキル（kicad-happy、pcba-design-skills、claude-pcb-designer、pcb-skill、vibehw-stack など）、(b) SPICE 用 MCP／スキル（ltspice-mcp、SPICEBridge、ltspice-agent-skill）、(c) データシート／部品調達用 MCP（pdf-mcp、SheetsData、Next Everything、JLCPCB parts MCP）、(d) 役割別サブエージェント集（pcb-review-team、hardware-agency-agents）。オーディオアンプや Class-D に特化したスキル・エージェントは見つからなかった。

### Cited Findings

**A. SPICE シミュレーション（Class-D の LC 出力フィルタ確認に直結）**
- **Cognitohazard/ltspice-mcp**：★106、2026-12-13 push、GPL-3.0、2026-03 作成。LTspice と ngspice の両方に対応する MCP。sweep・corner・Monte Carlo を 1 回の呼び出しで回し、ゲイン／位相マージン、ステップ応答、歪み、ノイズ、動作点を「単位つきの測定値」で返す。チェックしきれなかった範囲も報告する設計。README 自身が「Work in progress. Expect breaking changes」と書いている。インストールは Claude Code で `/plugin marketplace add cognitohazard/ltspice-mcp` → `/plugin install ltspice-mcp`、または `uv tool install ltspice-mcp`。同じ LTspice ウィンドウで人と共同編集する機能は Windows 版 LTspice 26.1 以降が条件 — [README](https://github.com/Cognitohazard/ltspice-mcp)
- **clanker-lover/spicebridge**：★53、最終 push 2026-04-06（8 か月更新なしで、やや古い）、GPL-3.0。ngspice 用 MCP で、ツールは 28 個。AC／過渡／DC 解析、帯域幅・ゲイン測定、Monte Carlo とワーストケース、11 種の回路テンプレート（E24 で値を自動計算）、データシートのパラメータから `.lib` を作るモデルウィザード、`.kicad_sch` 書き出し、`compare_specs` による仕様判定（PASS/FAIL）を備える。インストールは `pip install spicebridge` と `.mcp.json` 登録で、ngspice が PATH に必要 — [README](https://github.com/clanker-lover/spicebridge)
- **muhammad345ishar/ltspice-agent-skill**：★4、2026-12-09 push、MIT。依存ライブラリなしの Python で LTspice の `.asc/.asy/.raw/.log/.net` を読み書き・実行する Agent Skill。UTF-16LE の BOM なしファイル、`µ` の文字化け、「LTspice では M はミリ」といった落とし穴への対策を明記している。ngspice への切り替え手順の文書もある — [README](https://github.com/muhammad345ishar/ltspice-agent-skill)
- **gtnoble/ngspice-mcp**：★20、最終 push 2025-04-13（1 年 8 か月更新なしで古い）。D 言語製でビルドに dub が必要。netlist の読み込み、シミュレーション実行、ベクトルの取得だけの最小構成 — [README](https://github.com/gtnoble/ngspice-mcp)
- **xuio/ltspice-mcp**：★22、最終 push 2026-05-05、ライセンス表記なし。README の中身は確認していない — [GitHub search](https://github.com/xuio/ltspice-mcp)
- **aklofas/kicad-happy の spice スキル**：KiCad 回路図から RC/LC フィルタ、分圧、オペアンプ段などのサブ回路を検出し、テストベンチを自動生成して ngspice／LTspice／Xyce で実行する。計算値とシミュレーション結果の食い違いを報告し、Monte Carlo にも対応する — [README](https://github.com/aklofas/kicad-happy)

**B. 回路・設計レビュー（スキル／サブエージェント）**
- **aklofas/kicad-happy**：★2,059、2026-12-14 push、MIT。awesome-claude-code に掲載されている。スキルは kicad / spice / emc / datasheets / bom / digikey / mouser / lcsc / element14 / jlcpcb / pcbway。電源ツリー（帰還分圧からの Vout 計算、損失見積り）、ディレーティング（セラミックコンデンサ 50%／電解 80%）、熱（LDO・スイッチャのジャンクション温度推定、RθJA）、EMC（スイッチング高調波、PDN インピーダンス）、40 種のドメイン検出器（audio を含む）を持つ。GitHub Action 版もある — [README](https://github.com/aklofas/kicad-happy)、[awesome-claude-code](https://github.com/hesreallyhim/awesome-claude-code)
- **Keitark/pcba-design-skills**：★84、最終 push 2026-09-22、MIT。日本語 README あり。8 スキル構成（`manage-pcba-program`、`plan-electronic-product`、`qualify-pcba-sourcing`、`design-and-review-circuit`、`schematic-humanizer`、`pcb-layout-review`、`release-pcba-fabrication`、`operate-jlcpcb-order`）。各段階に「証拠」と「無効化ルール」があり、JLCPCB の見積・CPL プレビュー・カート手前まで扱う。CI で検証している — [README](https://github.com/Keitark/pcba-design-skills)
- **SPREsxm/claude-pcb-designer**：★30、最終 push 2026-09-13、MIT。1 つの SKILL.md から references を段階的に読み込む構成。決定論的な計算スクリプトが 11 個（配線幅、ビア電流、インピーダンス、LDO 熱マージン、降圧インダクタ、RC フィルタ、分圧、電力予算など）あり、Gerber/BOM/CPL のリリース監査ツールと CI を備える。インストールは `python scripts/install.py --target claude` — [README](https://github.com/SPREsxm/claude-pcb-designer)
- **7mudit14-svg/pcb-review-team**：★1、2026-10-19 作成・push、MIT。`/pcb-review` スキルと 9 つの役割別サブエージェント（circuit／component／power／PCB／mechanical／manufacturing／test など）に、それぞれ独立レビュワーがつく。決定論的チェック `pcb_checks.py` と、ルールベースのリリース判定がある。「JLCPCB-ready」をうたう — [README](https://github.com/7mudit14-svg/pcb-review-team)
- **ericshang98/hw-review**：★15、2026-06-01 に 1 回 push したきり、MIT、中国語。対象は嘉立创 EDA の `.epro2`。データシートの頁番号を根拠にして全ピンを検証する方針（「Evidence before claims」）。KiCad には非対応 — [README](https://github.com/ericshang98/hw-review)
- **Seahan1/hardware-agency-agents**：★47、2026-12-14 push、MIT。役割別の 60 スキル（10 領域：PCB、電源、EMC、検証など）、中英併記 — [README](https://github.com/Seahan1/hardware-agency-agents)
- **ctresb/hardware-design-toolkit**：★28、2026-11-08 の 1 日だけで作成・push、MIT。アイデアから部品選定・KiCad 基板・筐体 CAD（build123d／Blender）・量産見積りまでを扱う Claude Code プラグイン。`/plugin marketplace add ctresb/hardware-design-toolkit`。Blender、Freerouting、Java 21 など依存が重い — [README](https://github.com/ctresb/hardware-design-toolkit)
- **daishuge/pcb-skill**：★200、2026-12-14 push、MIT。EasyEDA Pro を MCP 経由で操作し、ログイン済みブラウザで部品購入を支払い直前まで進める。手はんだしやすいこと（裏面端子パッケージは使わない）や無料試作枠を重視する — [README](https://github.com/daishuge/pcb-skill)
- **makoshan/vibehw-stack**：★40、2026-11-12 作成、2026-12-14 push、MIT、中国語。JLC/LCSC の基礎部品選定、Gerber/BOM/CPL の物理的整合（裏面の鏡像チェック）、KiCad と嘉立创 EDA の 2 系統でのレビュー — [README](https://github.com/makoshan/vibehw-stack)
- **Mohit4Maq/pe-forge**：★1、最終 push 2026-11-15、MIT。パワエレ製品開発用のスーパーバイザーエージェント。P0〜P8 のゲート制で、LTspice による検証済みシミュレーションやシンボル・フットプリントとデータシートの照合を行う — [README](https://github.com/Mohit4Maq/pe-forge)
- 他に見つけたが内容は確認していないもの：hohoanganh/hw-agent-skills（★4）、masteine/oh-my-embedded-claude（★2）、Kemerd/claude-hardware-in-the-loop（★105、HIL・ファーム寄り）— [GitHub search](https://github.com/search?q=hardware+design+agent+skills&type=repositories)

**C. データシートの読み取り・抽出**
- **I-CAN-hack/pdf-mcp**：★83、最終 push 2026-10-19、MIT。PyMuPDF ベース。`get_table_of_contents`、`get_page_text`（markdown 形式も可）、`get_page_image`（ページを PNG 化し、図・グラフを画像で見られる）、`search_text`。README は「データシートやマニュアルの読み取り向け」と明記。インストールは `.mcp.json` に `uvx --from git+https://github.com/I-CAN-hack/pdf-mcp.git pdf-mcp` — [README](https://github.com/I-CAN-hack/pdf-mcp)
- **octoco-ltd/sheetsdata-mcp**：★14、2026-12-04 push、MIT（リポジトリはクライアント設定のみで、本体はホスト型 SaaS、アカウントと料金プランあり）。JLCPCB／Mouser／DigiKey を横断して部品を探し、データシートの各節をテキストと表で返す。動作条件が定格内かも判定する（README の例は「TPS54302 に 24V 入力・2.5A 出力で大丈夫か」）。awesome-mcp-servers の Embedded System 節に掲載 — [README](https://github.com/octoco-ltd/sheetsdata-mcp)、[awesome-mcp-servers](https://github.com/punkpeye/awesome-mcp-servers)
- **kicad-happy の datasheets スキル**：DigiKey／LCSC／element14／Mouser から PDF を自動取得（成功率 96% と自称）し、ピン配置・電気的特性・SPICE 係数を MPN 単位の JSON にキャッシュする。抽出品質にはスコアをつける — [README](https://github.com/aklofas/kicad-happy)
- **ByteAsk/ByteAsk-Embedded-MCP**：頁番号つきでデータシートやレジスタ資料を引用検索する（ホスト型）。awesome-mcp-servers 掲載 — [awesome-mcp-servers](https://github.com/punkpeye/awesome-mcp-servers)

**D. 部品選定・BOM（JLCPCB/LCSC 寄り）**
- **NextRealStudio/parts-mcp（Next Everything）**：★1、2026-10-20 作成。ホスト型 MCP。JLCPCB/LCSC の 63 万点以上（毎日更新）と DigiKey／Mouser のライブ価格を使い、BOM 一括チェック、同一パッケージでの代替品提案、JLC の Extended 部品手数料 $3 込みの価格計算を行う。発注代行の配送先は米・欧・英のみ — [README](https://github.com/NextRealStudio/parts-mcp)
- **nvsofts/jlcpcb-parts-mcp**：★33、最終 push 2025-04-20（古い）、GPL-3.0、日本語。yaqwsx/jlcparts の `cache.sqlite3` をローカルで検索する MCP。DB は自分でダウンロードする必要がある — [README](https://github.com/nvsofts/jlcpcb-parts-mcp)
- **bengineer19/digikey_mcp**：★37、2025-06-28 の 1 回だけ push（古い）。JPMarhefka/Partuno（★7、DigiKey+Mouser、2026-10 push）。dodid/jlc-selector（★0、立创商城の選定スキル／CLI／MCP、2026-11 作成）— [GitHub search](https://github.com/search?q=digikey+mcp&type=repositories)

**E. 厳選リスト（awesome 系）での扱い**
- awesome-claude-code（hesreallyhim、★60,012）でハードウェア関連として載っているのは kicad-happy だけだった（"hardware/pcb/kicad/spice/circuit" で grep）— [awesome-claude-code](https://github.com/hesreallyhim/awesome-claude-code)
- awesome-mcp-servers（punkpeye、★99,169）の「📟 Embedded System」節には ByteAsk-Embedded-MCP、sheetsdata-mcp、ProductOfAmerica/mcp-server-kicad が載っている。別の節には vibe-hardware-mcp（自動配線）と altium-designer-mcp がある。SPICE 系 MCP は 1 つも載っていない — [awesome-mcp-servers](https://github.com/punkpeye/awesome-mcp-servers)
- ComposioHQ/awesome-claude-skills（★81,626）、travisvn/awesome-claude-skills（★16,104）、BehiSecc/awesome-claude-skills（★10,552）の README を "hardware/pcb/kicad/electron/spice/circuit/datasheet" で grep したところ、エレクトロニクス関連は 0 件だった — [ComposioHQ](https://github.com/ComposioHQ/awesome-claude-skills)、[travisvn](https://github.com/travisvn/awesome-claude-skills)、[BehiSecc](https://github.com/BehiSecc/awesome-claude-skills)
- 参考として、KiCad MCP の最大手は mixelpixx/KiCAD-MCP-Server（★3,939）。詳細は別担当の範囲 — [GitHub search](https://github.com/mixelpixx/KiCAD-MCP-Server)

**F. オーディオ／Class-D 特化**
- "class-d amplifier claude"、"audio amplifier skill agent" で検索したがヒットは 0 件。"tpa3116 kicad" では TPA3116D2 の KiCad 実例リポジトリが 4 件（★0〜3）見つかった。copperWhispers/stereo-amp-module は「KiCad ソース、ガーバー、BOM、ベンチ測定」を含むとしている（2026-10-24 push）。Loredati-svg/TPA3116D2-Class-D-Amplifier（2026-11-30 push）、halfstudents/TPA3116D2-Stereo-Amplifier（12V、2×4Ω BTL、KiCad 10、2026-12-07 push）— [GitHub search](https://github.com/search?q=tpa3116+kicad&type=repositories)

### Inferences
- この案件で効きそうなのは SPICE と データシートの 2 系統。TPA3116D2 などの LC 出力フィルタ（例：10µH＋0.68µF、BTL 4Ω/8Ω）の周波数特性・ピーキング・負荷開放時の挙動は、TI の SPICE モデルがなくても受動部品だけの ngspice AC 解析で確認できる。ngspice は Linux で動くので、ltspice-mcp（ngspice バックエンド）か SPICEBridge がそのまま使える。
- kicad-happy の audio 検出器や熱推定は LDO／スイッチャ向けが中心で、Class-D アンプ IC の熱（PowerPAD、放熱）がどこまで扱えるかは README からは判断できない。
- 調べたスキル群はどれも MCU＋センサ基板の事例をもとにしている。アナログオーディオ固有のノウハウ（グラウンド分離、バランス入力の受け方、ポップノイズ、小音量時の残留ノイズ）が入っている形跡はなかった。

### Gaps
- arwidcool/BetterSPICE（★672）が MCP や AI 連携を持つかは確認していない（説明文が途中で切れていた）。
- 各リポジトリのコミット頻度、Issue の状況、実際の不具合報告は、repos API が使えず未確認。
- xuio/ltspice-mcp、hohoanganh/hw-agent-skills、oh-my-embedded-claude の中身は未確認。

## 2. 採用する価値があるのはどれか、誇大・低品質なのはどれか

### Takeaway
この案件に限れば、採用候補は (1) Anthropic 公式の pdf／xlsx スキル（すでに有効）、(2) データシート用の I-CAN-hack/pdf-mcp、(3) LC フィルタ確認用の ltspice-mcp（ngspice）か SPICEBridge、(4) レビューの観点集として kicad-happy または claude-pcb-designer の計算スクリプト、の 4 つ。★1〜30 の「アイデアから量産まで全自動」系は、締切 12/18 の案件には過剰で、検証もまだ浅い。

### Cited Findings
- 採用寄りと判断した根拠：
  - ltspice-mcp：1 年近く継続開発（2026-03 作成、2026-12-13 push）、★106、Claude Code の plugin marketplace で導入できる。ただし作者自身が WIP と明言している — [README](https://github.com/Cognitohazard/ltspice-mcp)
  - pdf-mcp：ツールが 5 つだけで小さく、MIT、テストあり、`uvx` 1 行で導入できる。ページを画像化できるので、データシートのグラフ（効率・THD・熱ディレーティング曲線）も読める — [README](https://github.com/I-CAN-hack/pdf-mcp)
  - kicad-happy：★2,059 で、ハードウェア系では抜きん出て多い。awesome-claude-code に掲載され、開発も毎日続いている — [README](https://github.com/aklofas/kicad-happy)
  - claude-pcb-designer：計算をスクリプトで行い、LLM に推測させない。CI で検証している — [README](https://github.com/SPREsxm/claude-pcb-designer)
- 慎重にすべきと判断した根拠：
  - pcb-review-team（★1、1 日で作成）、ctresb/hardware-design-toolkit（★28、1 日で作成）、Next Everything（★1）は外部からの検証がほとんどない — 各 README と GitHub 検索のメタデータ
  - daishuge/pcb-skill：EasyEDA Pro が前提で、ブラウザ操作の自動承認設定まで案内している。KiCad を使う本案件とは前提が合わない — [README](https://github.com/daishuge/pcb-skill)
  - hw-review と vibehw-stack は嘉立创 EDA（`.epro2`）中心で、中国語 — [hw-review](https://github.com/ericshang98/hw-review)、[vibehw-stack](https://github.com/makoshan/vibehw-stack)
  - 更新が止まっているもの：gtnoble/ngspice-mcp（2025-04）、nvsofts/jlcpcb-parts-mcp（2025-04）、bengineer19/digikey_mcp（2025-06）、SPICEBridge（2026-04）— GitHub 検索のメタデータ
  - SheetsData と Next Everything はホスト型 SaaS で、アカウント登録が必要（SheetsData は有料プランあり）— [sheetsdata README](https://github.com/octoco-ltd/sheetsdata-mcp)、[parts-mcp README](https://github.com/NextRealStudio/parts-mcp)

### Inferences
- 「メーカー推奨回路に従い、独自の工夫は最小限」という本プロジェクトの方針からすると、自律的に設計まで進めるエージェントより、「データシートを正確に読む」道具と「計算・シミュレーションで検算する」道具を優先するのが合っている。
- 締切が近いので、導入に手間がかかるもの（Blender、EasyEDA ブリッジ、D コンパイラ）は避けるべき。pdf-mcp（uvx）と ltspice-mcp（plugin）なら導入は数分で済むと見込まれる（実際には試していない）。
- GPL-3.0 の MCP はローカルのツールとして使うだけなら、設計データのライセンスには影響しないと考えられる（法的な確認はしていない）。

### Gaps
- 各ツールを実際に Class-D の LC フィルタや TPA3116D2 のデータシートで試した評価はしていない。
- TI の TPA3116D2 の SPICE（PSpice）モデルが ngspice／LTspice で動くかは未確認。

## 3. Anthropic 公式スキル（anthropics/skills）で関係するもの

### Takeaway
anthropics/skills（★207,950、2026-12-04 push）の `pdf` と `xlsx` がそのまま使える。このセッションでも `anthropic-skills:pdf` と `anthropic-skills:xlsx` としてすでに有効になっている。

### Cited Findings
- このリポジトリは docx／pdf／pptx／xlsx の文書スキルを公開している。どれも Claude のファイル作成機能の中身として使われているもので、Apache 2.0（一部は source-available）。README には「demonstration and educational purposes」という但し書きがある — [anthropics/skills README](https://github.com/anthropics/skills)
- `pdf` スキルは pypdf などを使ったテキスト・表の抽出、OCR、ページ分割を扱う — [skills/pdf/SKILL.md](https://github.com/anthropics/skills/blob/main/skills/pdf/SKILL.md)
- `xlsx` スキルは .xlsx/.csv の読み書き、数式、整形を扱う。JLCPCB 用の BOM（Comment, Designator, Footprint, LCSC Part #）や CPL の CSV 整形に使える — [skills/xlsx/SKILL.md](https://github.com/anthropics/skills/blob/main/skills/xlsx/SKILL.md)

### Inferences
- データシートの表（Recommended Operating Conditions、PVCC と出力の関係）を抜き出すのは pdf スキルで足りる。効率や熱のグラフを読むには、ページを画像として見られる pdf-mcp の方が向いている。

### Gaps
- pdf スキルで TI データシート（多段組・表の多い PDF）を抽出したときの精度は試していない。

## 4. Claude Code を使うハードウェアプロジェクトのテンプレート（PCB 案件の CLAUDE.md の例）

### Takeaway
そのまま使える「PCB 用 CLAUDE.md テンプレート」専用のリポジトリは見つからなかった。代わりに、John-owo/pcb-agent-workflow（KiCad 10＋JLCPCB、繁体字中国語）にプロジェクト雛形・チェックリスト・人とエージェントの協業ルールがまとまっており、これが一番参考になる。Keitark/pcba-design-skills の段階ゲートと成果物定義も、CLAUDE.md の作業ルールに取り込める。

### Cited Findings
- John-owo/pcb-agent-workflow：★86、2026-12-04 push、MIT。KiCad 10 で 4 層 GNSS 基板を JLCPCB で製造した実体験をもとにしている。中身は、送る前のチェックリスト（人とエージェントの両方が使う想定）、協業ルール（書き込むのは 1 人だけ、WORKLOG、レビューは最大 2 往復、ユーザーの同意が要る操作の一覧）、KiCad CLI と KiCad MCP の役割分担、リリースパッケージ（ハッシュ一覧）、JLC 発注手順（Basic／Extended、BOM/CPL）、JLC 生産稿を元のガーバーと比べるスキル、読みやすい回路図スキル（netlist を比べて回路が変わっていないことを確かめる）— [README](https://github.com/John-owo/pcb-agent-workflow)
- Keitark/pcba-design-skills：段階ごとに成果物を決めている（`product-brief.yaml`、`circuit-review.md`、`sourcing-lock.csv`、`release-manifest.json` など）。日本語 README あり — [README](https://github.com/Keitark/pcba-design-skills)
- SPREsxm/claude-pcb-designer：設計・レビュー・リリース・RFQ・電力予算・立ち上げ（bring-up）のテンプレート集を同梱 — [README](https://github.com/SPREsxm/claude-pcb-designer)
- GitHub で "kicad claude code template CLAUDE.md" を検索したがヒットは 0 件 — [GitHub search](https://github.com/search?q=kicad+claude+code+template+CLAUDE.md&type=repositories)

### Inferences
- 本リポジトリの CLAUDE.md には、すでに役割分担と JLCPCB 在庫品のルールが書かれている。追加する価値がありそうなのは、pcb-agent-workflow 流の「発注前チェックリスト」「ユーザーの同意が要る操作」「BOM の LCSC 番号を固定（sourcing-lock）」の 3 点。

### Gaps
- `search/code` で `CLAUDE.md` と `kicad_pro` が同じリポジトリにある例を網羅的に探すところまではしていない（呼び出し回数の上限のため）。
