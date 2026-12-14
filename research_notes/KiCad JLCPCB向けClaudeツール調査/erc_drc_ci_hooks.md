# KiCad 検証・出力の自動化ハーネス（ERC/DRC・CI・Claude Code フック）

調査日: 2026-12-14。この Claude Code クラウドコンテナ（Ubuntu 24.04.5、root、Docker CLI はあるがデーモンなし）で実際に試した結果を含む。「実機検証」と書いた項目は、このセッションで実行して確認したもの。

注意: このセッションのネットワーク設定では docs.kicad.org、kibot.readthedocs.io、api.launchpad.net に接続できない。そのため KiCad と KiBot のドキュメントは raw.githubusercontent.com 上のソース、Web 検索の抜粋、`kicad-cli --help` の実際の出力から確認した。gh の REST API は search エンドポイントだけ使えた（`repos/...` は 403）。

## 1. kicad-cli（公式）の機能：ERC、DRC、レンダリング、出力、JSON レポート

### Takeaway
2026年12月時点の安定版は KiCad 10.0.x（最新 10.0.9）。kicad-cli だけで、ERC/DRC の JSON レポート（違反があれば exit 5）、回路図の PDF/SVG、3D の PNG レンダー、ガーバー、ドリル、位置ファイル（CPL）、BOM CSV をすべてヘッドレスで出力できる。このコンテナでも全コマンドが動いた（実機検証）。追加ツールを入れなくても、レビューと発注データ生成に必要なものは kicad-cli で揃う。

### Cited Findings
- KiCad 公式 Docker イメージ `kicad/kicad` の最新タグは `10.0.9` / `10.0` / `10.0.9-full`（2026-12-13 更新）。累計 pull は約 63.5 万回。`-full` は 3D モデルなどを含む大きい版 — [Docker Hub kicad/kicad tags API](https://hub.docker.com/v2/repositories/kicad/kicad/tags?page_size=15)
- 公式イメージ `kicad/kicad:10.0`（amd64）は 13 レイヤ、圧縮で約 777 MB、展開すると約 2.6 GB。ベースは Debian 13 (trixie)（実機検証：registry-1.docker.io から取得して展開） — [Docker Hub kicad/kicad](https://hub.docker.com/r/kicad/kicad)
- `kicad-cli version` は `10.0.9` を返した（実機検証） — [Docker Hub kicad/kicad](https://hub.docker.com/r/kicad/kicad)
- `kicad-cli pcb` のサブコマンドは `drc`、`export`、`import`、`render`、`upgrade`。`kicad-cli sch` は `erc`、`export`、`upgrade`。`kicad-cli jobset run` もある（実機 `--help` で確認） — [KiCad 10.0 CLI リファレンス](https://docs.kicad.org/10.0/fr/cli/cli.html)
- `pcb export` の出力先: gerbers, drill, pos, svg, pdf, dxf, step, stpz, glb, stl, ply, vrml, u3d, brep, xao, ipc2581, odb, ipcd356, gencad, ps, stats。hpgl は「KiCad 10.0 で非対応」。`sch export` の出力先: bom, netlist, pdf, svg, dxf, ps, hpgl, python-bom（実機 `--help`） — [KiCad 10.0 CLI リファレンス](https://docs.kicad.org/10.0/fr/cli/cli.html)
- `pcb drc` には `--format`、`--output`、重大度フラグ（`--severity-*`）、`--schematic-parity` がある — [KiCad 10.0 CLI リファレンス](https://docs.kicad.org/10.0/fr/cli/cli.html)
- 実機検証（KiCad 付属デモ `pic_programmer`）:
  - `kicad-cli sch erc --format json --severity-all --exit-code-violations -o erc.json X.kicad_sch` → 違反ありで **exit 5**。JSON のトップレベルキーは `$schema, coordinate_units, date, ignored_checks, included_severities, kicad_version, sheets, source`。違反は `sheets[].violations[]` に入り、各要素は `{type, severity, description, items:[{description, pos:{x,y}, uuid}]}`。
  - `kicad-cli pcb drc --format json --schematic-parity --exit-code-violations -o drc.json X.kicad_pcb` → exit 5。キーは `violations`、`unconnected_items`、`schematic_parity`（基板と回路図の不一致）など。
  - ライブラリテーブル（`~/.config/kicad/10.0/fp-lib-table`、`sym-lib-table`）が無いと、「footprint library 'Capacitor_THT' が構成に含まれない」という警告が ERC で多数、DRC で 41 件出た。`/usr/share/kicad/template/` のテーブルをコピーすると、`--severity-error` で ERC 0 件、DRC 0 件、exit 0 になった。
  - 所要時間: ERC 約5.1秒、DRC 約5.2秒、`pcb render --quality high` 約9.6秒、`sch export svg` 約0.5秒。
  - `pcb render --side top -w 1600 -h 1000 -o top.png` で、Claude の Read ツールで画像として見られる PNG ができた（基板上面の 3D 表示。シルク、パッド、配線、部品モデルが見える）。
  - `sch export pdf`、`pcb export svg --layers F.Cu,F.SilkS,Edge.Cuts --mode-single`、`pcb export gerbers`、`pcb export drill`、`pcb export pos --format csv --units mm --side both`、`sch export bom --fields ... --group-by Value,Footprint` はすべて exit 0 で出力された。
- `pcb render` のオプション（実機 `--help`）: `--side top|bottom|left|right|front|back`、`--quality basic|high|user|job_settings`、`-w/-h`（既定 1600×900）、`--background default|transparent|opaque`、`--preset`、`--use-board-stackup-colors`、`--floor`、`--perspective`、`--zoom`、`--pan`、`--pivot`、`--rotate 'X,Y,Z'`（例 `-45,0,45` で等角図）、照明系（`--light-*`）、`--variant` — [KiCad doxygen command_pcb_render.cpp](https://docs.kicad.org/doxygen/command__pcb__render_8cpp_source.html)
- ERC/DRC は既定では違反があっても exit 0 を返す。ゲートに使うには `--exit-code-violations` が必要で、CI では「5 = 違反あり、それ以外の非0 = 実行エラー」と解釈するよう勧めている（コミュニティ資料。exit 5 は上の実機検証で確認） — [claudepluginhub: use-kicad-cli checks](https://www.claudepluginhub.com/commands/daisycatts-hardware-hardware/skills/use-kicad-cli/references/checks)
- Ubuntu 24.04 の標準 apt にある `kicad` は 7.0.11（実機 `apt-cache policy kicad`）。古すぎて KiCad 9/10 のファイルには使えない。
- KiCad 10 を Ubuntu に入れる公式の方法は `sudo add-apt-repository ppa:kicad/kicad-10.0-releases && sudo apt install kicad` — [kicad-cli-extended README](https://github.com/Hybirdss/kicad-cli-extended)

### Inferences
- このコンテナでは PPA が使えない可能性が高い。PPA のパッケージは ppa.launchpadcontent.net から配られており、許可されているのは *.ubuntu.com だけ（api.launchpad.net は 403 だった。ppa.launchpadcontent.net は試していない）。代わりに **registry-1.docker.io から公式イメージのレイヤを直接取得し、展開して chroot で kicad-cli を実行する方法**が、Docker デーモンなしで 36 秒で動いた。いま使える手段の中ではいちばん確実。
- 手順の骨子（SessionStart フックにできる）: (1) auth.docker.io でトークンを取得 → (2) `kicad/kicad:10.0` の amd64 マニフェストを取得 → (3) 各レイヤの blob を `tar -xz` で 1 つのディレクトリに展開 → (4) `/proc` と `/dev` を bind mount → (5) `chroot $ROOT kicad-cli ...`。リポジトリも bind mount するか、コピーして渡す。2.6 GB 展開するので、セッションごとに作り直すよりキャッシュした方がよい。
- whiteout ファイル（レイヤ間の削除）は単純な tar 展開では処理されない。そのせいか fontconfig の設定ファイルが壊れたらしく「Fontconfig error」が大量に出た。出力には影響しなかったが、PDF/SVG のフォントに影響する可能性はある。`crane export` や `undocker` などでレイヤを正しく平坦化すれば避けられるはず（未検証）。
- KiCad のメジャーバージョンはユーザーの PC と CI でそろえる必要がある。KiCad 10 で保存したファイルは KiCad 9 で開けないので、ユーザーのバージョンを最初に確認すること。プロジェクトの仕様書には KiCad のバージョンがまだ書かれていない。
- JLCPCB 向けの BOM と CPL は、kicad-cli の `sch export bom`（`LCSC` フィールド指定）と `pcb export pos` で作れる。ただし JLCPCB 形式（列名 `Designator, Val, Package, Mid X, Mid Y, Rotation, Layer`、回転補正）への変換は別途必要。

### Gaps
- `--format json` の正式なスキーマ（`$schema` の URL が指す先）は、docs.kicad.org に接続できず確認していない。
- `kicad-cli jobset run`（KiCad 9 以降の .kicad_jobset で出力をまとめる機能）の詳細は確認していない。
- ppa.launchpadcontent.net がこの環境で使えるかは試していない（試す前にプロキシから「ホストを総当たりで試すな」と指示された）。

## 2. KiBot と Docker イメージ、GitHub Action、その他のアクション

### Takeaway
KiBot（INTI-CMNB）は今も活発に開発されている。最新リリースは 1.9.1（2026-07-28）で、KiCad 9 用と 10 用の Docker イメージ（`ghcr.io/inti-cmnb/kicad10_auto(_full)`）と GitHub Action（`INTI-CMNB/KiBot@v2_k10` / `v2_k9`）がある。ERC/DRC、回路図 PDF、PCB 画像（PcbDraw と 3D レンダー）、ガーバー、iBOM、JLCPCB 向け出力を YAML 1 つで設定でき、CI としてはいちばん完成度が高い。ただし設定の学習コストは kicad-cli の素のスクリプトより大きい。

### Cited Findings
- KiBot の PyPI 最新版は 1.9.1（2026-07-28）。それ以前は 1.9.0（2026-05-12）、1.8.5（2025-11-26） — [PyPI kibot](https://pypi.org/project/kibot/)
- GitHub リポジトリは https://github.com/INTI-CMNB/KiBot（スター数は、このセッションの GitHub API 制限で取得できなかった） — [PyPI kibot](https://pypi.org/project/kibot/)
- KiBot の CI ドキュメント（master）にあるイメージ表: `ghcr.io/inti-cmnb/kicad10_auto_full:latest`（最新リリース、KiCad 10.x）、`kicad9_auto_full:latest`（9.0.7）、`kicad10_auto_full:1.9.0`（KiCad 10.0.4）、`:dev` は git の最新コード — [KiBot docs usage_with_ci_cd.rst (raw)](https://raw.githubusercontent.com/INTI-CMNB/KiBot/master/docs/source/usage_with_ci_cd.rst)
- GHCR の実際のタグ（2026-12-14 取得）: `kicad10_auto_full` には `1.9.1-2_k10.0.5_d13.2_b4.2.4LTS` や `dev_1.9.2-*_k10.0.5...` など 27 タグ。`kicad9_auto_full` には `1.9.1-2_k9.0.7_...` など 52 タグ — [ghcr.io/inti-cmnb/kicad10_auto_full](https://github.com/INTI-CMNB/kicad_auto/pkgs/container/kicad10_auto_full)
- kicad_auto イメージ（スター72、2026-12-01 更新）は、KiBot、KiAuto（ERC/DRC/印刷）、KiBoM、InteractiveHtmlBom、KiCost、kicad-git-filters、KiDiff、KiKit を同梱している。KiCad 10 版の例: `kicad10_auto:1.9.0` = KiBot 1.9.0 / KiCad 10.0.4 / Debian 13.2 / iBoM 2.11.2 / KiDiff 2.6.0 / KiKit 1.8.0 — [INTI-CMNB/kicad_auto README](https://github.com/INTI-CMNB/kicad_auto)
- Docker Hub の `setsoft/kicad_auto` には `ki10`、`ki9`、`ki8` タグがあり、2026-11-05 に更新されている — [Docker Hub setsoft/kicad_auto tags](https://hub.docker.com/r/setsoft/kicad_auto)
- GitHub Action のタグ: `v2_k10`（最新リリース + KiCad 10.x）、`v2_dk10`（git 版 + KiCad 10）、`v2_k9`（KiCad 9.0.7）、`v2_dk9` — [KiBot docs: Usage for CI/CD (latest)](https://kibot.readthedocs.io/en/latest/usage_with_ci_cd.html)
- Action の入力: `config`（省略すると `*.kibot.yaml` を自動検出）、`dir`、`board`、`schema`、`targets`（`__NONE__` にするとプリフライト=ERC/DRC だけ実行）、`skip`、`variant`、`quickstart: YES`（設定なしで全部生成）、`install3D`、`cache3D`、`verbose`、`additional_args`。実体は Docker ベースのアクション — [KiBot action.yml (raw)](https://raw.githubusercontent.com/INTI-CMNB/KiBot/master/action.yml)
- ドキュメントにあるワークフロー例: `on: push/pull_request (paths: **.kicad_sch, **.kicad_pcb)` → `actions/checkout` → `INTI-CMNB/KiBot@v2_k8` with `config: config.kibot.yaml` → `actions/upload-artifact`（`if: always()` で失敗時も成果物を残す） — [KiBot docs usage_with_ci_cd.rst (raw)](https://raw.githubusercontent.com/INTI-CMNB/KiBot/master/docs/source/usage_with_ci_cd.rst)
- KiBot の出力設定には PcbDraw（2D の基板画像）と render_3d（3D レンダー）がある — [KiBot PcbDrawOptions](https://kibot.readthedocs.io/en/latest/configuration/outputs/PcbDrawOptions.html); [KiBot Render3DOptions v1.9.1](https://kibot.readthedocs.io/en/v1.9.1/configuration/outputs/Render3DOptions.html)
- テンプレート: nguyen-v/KDT_Hierarchical_KiBot（スター223、2026-10-22 push）は KiBot を使った CI/CD テンプレート。ElectronicCats/Template-Project-KiCAD-CI（スター3、2026-12-11）、ducbin11903/KiCad10-KiBot-Template（2026-11-20）もある — GitHub search API（`q=KiBot`、`q=kibot action`） / [KDT_Hierarchical_KiBot](https://github.com/nguyen-v/KDT_Hierarchical_KiBot)
- nerdyscout/kicad-exports（スター79）の最終 push は 2021-11-28 で、KiCad 5 向け。もう使えない — [nerdyscout/kicad-exports](https://github.com/nerdyscout/kicad-exports)
- productize/kicad-automation-scripts（スター96）の最終 push は 2022-04 で、こちらも古い — [productize/kicad-automation-scripts](https://github.com/productize/kicad-automation-scripts)
- 公式の `kicad/kicad` イメージを `container:` に指定し、kicad-cli を直接呼ぶ方法も取れる（KiCad 10.0.9 まで追従。上記の実機検証を参照） — [Docker Hub kicad/kicad](https://hub.docker.com/r/kicad/kicad)

### Inferences
- GitHub Actions には 2 通りの作り方がある。(a) `container: kicad/kicad:10.0` で kicad-cli を直接呼ぶ数十行のシェル。(b) `INTI-CMNB/KiBot@v2_k10` と `.kibot.yaml`。今回のように期限が短く「確実に完成」を優先するなら、kicad-cli を直接使う (a) の方が依存が少なく、デバッグもしやすい。iBOM や見栄えのよい PcbDraw 画像が欲しいなら (b)。
- KiBot の `quickstart: YES` は設定ファイルなしで全出力を試せるので、最初の動作確認には向いている。
- KiBot の Docker イメージは ghcr.io にあり、このコンテナからもタグ一覧を取得できた。必要ならローカルでも、レイヤ展開 + chroot の方法で KiBot を動かせるはず（未検証）。

### Gaps
- INTI-CMNB/KiBot のスター数と最新コミット日は、このセッションの gh API 制限で取得できなかった。
- `v2_k10` タグが指す KiCad の正確なパッチ版（10.0.4 か 10.0.5 か）は、ドキュメントと GHCR タグで食い違いがある（ドキュメントは 1.9.0 = 10.0.4、GHCR の 1.9.1-2 = 10.0.5）。

## 3. 視覚的な差分（KiCad-Diff / kiri / KiDiff など）と InteractiveHtmlBom

### Takeaway
コミット間の目視差分には、kiri（スター725）、KiCad-Diff（スター295）、KiDiff（PDF 差分、kicad_auto に同梱、KiBot の `diff` 出力から使える）がある。どれも内部では kicad-cli か pcbnew で SVG を出して比べている。InteractiveHtmlBom（スター4,687、2026-12 も更新あり）は人が組み立てるときに役立つが、Claude のレビューにはあまり効かない。

### Cited Findings
- leoheck/kiri: スター725、最終 push 2026-06-22。KiCad 5 以降に対応。回路図は KiCad 7 以降なら kicad-cli で、レイアウトは KiCad-Diff（pcbnew Python）で SVG にして比べる — [leoheck/kiri](https://github.com/leoheck/kiri)
- kiri-docker（スター20、2025-04-07）で Docker 実行できる — [leoheck/kiri-docker](https://github.com/leoheck/kiri-docker)
- Gasman2014/KiCad-Diff: スター295、最終 push 2026-12-01。各レイヤを SVG にして Web ギャラリーで差分を表示する。依存は KiCad 5 以降、Python3、wxPython、Git/Fossil/SVN — [Gasman2014/KiCad-Diff](https://github.com/Gasman2014/KiCad-Diff)
- INTI-CMNB/KiDiff: スター44、2026-09-21 push。2 つの KiCad PCB/SCH の変更点を PDF にする。git プラグインとしても使える — [INTI-CMNB/KiDiff](https://github.com/INTI-CMNB/KiDiff)
- sksat/kicadiff（スター10、2026-12-10）、uchan-nos/kicad-diff-visualizer（スター66、2025-08）もある — GitHub search API（`q=kicad-diff`） / [sksat/kicadiff](https://github.com/sksat/kicadiff)
- openscopeproject/InteractiveHtmlBom: スター4,687、2026-12-10 push。KiCad などの基板から、部品位置をハイライトできる HTML BOM を作る — [InteractiveHtmlBom](https://github.com/openscopeproject/InteractiveHtmlBom)
- Hybirdss/kicad-cli-extended（`kce`、スター27、2026-11-10）は kicad-cli を包んで JSON で返す CLI で、`project compare`（ジオメトリ差分、ビジュアルバンドル）、`fab package --preset jlcpcb --require-lcsc`（DRC にエラーがあれば止める）、`kce skill install --target claude`（Claude Code 用スキル）を持つ。KiCad 10 専用 — [Hybirdss/kicad-cli-extended](https://github.com/Hybirdss/kicad-cli-extended)

### Inferences
- Claude にとっていちばん扱いやすい差分は、前後の `pcb render` PNG と `sch export svg/pdf` を並べて Read ツールで見ること。kiri の Web UI はブラウザがないとあまり活きない。
- 今回のように小さい 2 層基板なら、差分ツールを入れず、PR ごとに画像を作って比べるだけで足りる可能性が高い。

### Gaps
- kiri と KiCad-Diff が KiCad 10 で動くことを明記した資料は見つからなかった（kiri は「KiCad >= 5」とだけ書いている）。

## 4. Claude Code のフック、SessionStart、ハードウェア向けの事例、画像レビュー用スキル

### Takeaway
Claude Code のフックはクラウドセッション（Web）でも動く。リポジトリの `.claude/settings.json` に書いたものだけが読まれる。SessionStart で KiCad を用意し、PostToolUse（または Stop）で kicad-cli の ERC/DRC を走らせて `additionalContext` か exit 2 で結果を Claude に返す、という構成が取れる。ただ、今回の運用ではユーザーが GUI で編集して push し、Claude はそれを読むだけなので、PostToolUse より「SessionStart で環境構築 → レビュー用スクリプトを手動か Stop で実行」の方が合う。KiCad に特化した公式のフック事例は見つからなかった。いちばん近い既存資産は kicad-happy（Claude Code プラグイン、スター2,059）。

### Cited Findings
- フックイベントには SessionStart、PostToolUse、Stop、PostToolBatch、FileChanged などがある。SessionStart の matcher は `startup|resume|clear|compact|fork` — [Claude Code Hooks reference](https://code.claude.com/docs/en/hooks)
- PostToolUse は実行済みのツールを止められない。exit 2 なら stderr が Claude に表示される。JSON で `decision: "block"` と `reason` を返すか、`hookSpecificOutput.additionalContext` を返すと、システムリマインダーとして Claude に届く — [Claude Code Hooks reference](https://code.claude.com/docs/en/hooks)
- matcher の `"Edit|Write"` は完全一致のリスト。コマンドは `${CLAUDE_PROJECT_DIR}/.claude/hooks/xxx.sh` のように書く — [Claude Code Hooks reference](https://code.claude.com/docs/en/hooks)
- `async: true` でバックグラウンド実行になる。`asyncRewake: true` なら終了時に exit 2 で Claude を起こす。command フックの既定タイムアウトは 600 秒 — [Claude Code Hooks reference](https://code.claude.com/docs/en/hooks)
- クラウドセッションではフックが動き、`$CLAUDE_CODE_REMOTE` が `"true"` になる。ローカルの `~/.claude/settings.json` は読まれないので、フックはプロジェクト側に置く必要がある — [Claude Code Hooks reference](https://code.claude.com/docs/en/hooks)
- aklofas/kicad-happy: スター2,059、2026-12-14 push。Claude Code、Codex などで使えるスキル集で、`/plugin install kicad-happy@kicad-happy` で入る。回路図/PCB 解析、EMC、SPICE、デレーティング、LCSC 検索を行い、KiCad 9 と 10 に完全対応。解析スクリプトは**純 Python で、KiCad のインストールは不要** — [aklofas/kicad-happy](https://github.com/aklofas/kicad-happy)
- kicad-happy には GitHub Action（`aklofas/kicad-happy@v3`）もある。PR ごとにコミットステータスと構造化レビューコメントを付け、`diff-base: true` でベースとの比較もする。`anthropics/claude-code-action@v1` と組み合わせて Claude に自然文レビューを書かせる例もあり、費用は API で 1 PR あたり約 $1〜3 と記載 — [kicad-happy github-action.md](https://github.com/aklofas/kicad-happy/blob/main/github-action.md)
- MCP サーバーの例: mixelpixx/KiCAD-MCP-Server（スター3,939、2026-12-07）、oaslananka/kicad-mcp-pro（スター301、ERC/DRC、DFM、BOM）、claynicholson/copper-kicad-mcp（スター150、ERC/DRC、JLCPCB 用ファブファイル）、Seeed-Studio/kicad-mcp-server（スター247） — GitHub search API（`q=kicad mcp`、`q=claude kicad`） / [mixelpixx/KiCAD-MCP-Server](https://github.com/mixelpixx/KiCAD-MCP-Server)
- `kce skill install --dir ./.claude/skills` でプロジェクトローカルに Claude 用スキルを入れられる。`kce --json check erc --fail-on-error` で ERC ゲートになる — [Hybirdss/kicad-cli-extended](https://github.com/Hybirdss/kicad-cli-extended)
- KiCad 用の Claude Code フックやスキルを含む小規模リポジトリとして mwfigueroa/Claude-Electronics（スター0、2026-08）が見つかった。実績はほぼない — GitHub search API（`q=kicad claude code hook`）

### Inferences
- このプロジェクトに推奨する構成（優先順位「確実に完成」に合わせ、最小限にする）:
  1. **GitHub Actions**（`.github/workflows/kicad.yml`）: `container: kicad/kicad:10.0`（ユーザーが 9 なら `9.0`）で `sch erc` / `pcb drc --schematic-parity` を `--exit-code-violations` 付きで走らせ、JSON、回路図 PDF、top/bottom の render PNG、ガーバー、ドリル、pos、BOM を artifact にアップロードする。PR のステータスチェックとして、Claude がいなくても動く。
  2. **Claude Code の SessionStart フック**（`.claude/settings.json` と `.claude/hooks/setup-kicad.sh`、`CLAUDE_CODE_REMOTE=true` のときだけ実行）: registry-1.docker.io から `kicad/kicad:10.0` のレイヤを展開し、chroot ラッパー `kicad-cli` を作る（今回の実機検証で 36 秒、2.6 GB）。あわせて `/usr/share/kicad/template/*-lib-table` を `~/.config/kicad/10.0/` にコピーする。`async: true` にすればセッション開始を待たせない。
  3. **レビュー用スクリプト**（例 `tools/review.sh`）: ERC/DRC の JSON を要約し、PNG と PDF を `build/` に出す。Claude はそれを Read で見て指摘する。PostToolUse は、Claude がフットプリントやシンボルのライブラリファイル（.kicad_sym/.kicad_mod）を編集したときに ERC を回す用途に限るのがよい。
  4. 任意: kicad-happy をプラグインとして入れ、設計レビューの観点（デレーティング、デカップリング）を補う。
- 外部ツールの設定やキャッシュは、chroot の rootfs をセッション間で持ち越せないと毎回 36 秒＋展開がかかる。クラウド環境のセットアップスクリプトに入れるかどうかは親エージェントの判断に任せる。

### Gaps
- PostToolUse で kicad-cli ERC を走らせる、KiCad 専用の公開フック事例（スター付きのリポジトリ）は見つからなかった。
- PCB や回路図を画像にして Claude にレビューさせる専用スキルは、kicad-happy と kce の一部機能のほかに確認できなかった。kicad-happy が画像レンダリングを含むかは README を grep した範囲では確認できなかった（解析が中心）。
- whiteout を正しく扱った rootfs 展開（crane/undocker）は試していない。
