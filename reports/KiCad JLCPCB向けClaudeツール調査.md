# 公式 kicad-cli を土台にしてレビュー専用の道具を足す

**最適な構成は、公式の kicad-cli を土台にして、その上にレビュー専用の道具を 2〜3 個足すものです。「多機能な KiCad MCP」は選びません。** 具体的には、①公式 Docker イメージから取り出した kicad-cli で ERC・DRC・回路図と基板の照合・レンダー画像・BOM/CPL を自動で検査する仕組み（このコンテナで実際に動くことを確認済み）、②KiCad 本体なしで回路図と基板を解析できる Claude Code プラグイン aklofas/kicad-happy、③データシートを正確に読む pdf スキル（導入済み）と I-CAN-hack/pdf-mcp、の順に入れます。④ngspice による LC 出力フィルタの検算は、余裕があれば足します。一方、★3.9k の mixelpixx/KiCAD-MCP-Server のように回路図や基板を書き換える MCP は、ユーザーが GUI で編集しているファイルと衝突します。「Claude はレビュー、ユーザーが作図」という役割分担にも合いません。JLCPCB 部品検索用の MCP は、このコンテナではすべて動きません。どれも JLCPCB・LCSC・EasyEDA などのホストに依存していて、それらへの接続が拒否されるためです。最大の不確定要素はツールではなく、**ユーザーが使う KiCad のメジャーバージョン**です。KiCad 10 で保存したファイルは KiCad 9 では開けず、Ubuntu 標準の apt で入る KiCad は 7.0.11 なので、ここが決まらないと検査環境を組めません。12/18 の発注までに使える日は実質 4 日しかありません。そのため「設計を自動でやってくれる道具」は入れず、「データシートを読み違えない」「発注前の検査を漏らさない」ための道具だけに絞るのが、「確実に完成させる」「メーカー推奨回路に従い独自の工夫は最小限」という方針に最も合います。

## 推奨順位：ヘッドレス、読み取り専用、導入が数分、の 3 条件で絞る

候補は 2026 年に入って急に増え、KiCad 向けの MCP だけで 15 件以上あります。ただし、このプロジェクトの条件で残るものは少数です。条件は 3 つです。1 つ目は、GUI のないクラウド Linux で動くこと。2 つ目は、ユーザーのファイルを書き換えないこと。3 つ目は、許可されているホスト（registry-1.docker.io、ghcr.io、github.com、pypi.org）だけで導入できること。この 3 つで絞ると、推奨順位は次の表のとおりです。

| 順位 | 道具 | 役割 | このコンテナで動くか | 判断 |
|---|---|---|---|---|
| 1 | 公式 kicad-cli（`kicad/kicad` イメージ）＋検査スクリプト／GitHub Actions | ERC・DRC・回路図と基板の照合・画像・ガーバー・BOM/CPL | 動く（実機で確認済み） | 必須 |
| 2 | aklofas/kicad-happy（プラグイン） | 設計レビュー（電源の系統、ディレーティング、EMC、SPICE） | 解析部分は動く。部品検索は動かない | 強く推奨 |
| 3 | pdf スキル（導入済み）＋ I-CAN-hack/pdf-mcp | データシートの表とグラフの読み取り | 動く見込み（github.com から uvx で取得） | 強く推奨 |
| 4 | Cognitohazard/ltspice-mcp（ngspice）または SPICEBridge | LC 出力フィルタの周波数特性の検算 | ngspice の入手方法による（未検証） | 任意 |
| 5 | jvanderberg/kicad-skills のチェックスクリプト | LCSC 番号フィールド・フットプリントの整合確認 | kicad-cli と pcbnew が必要 | 一部だけ参考にする |
| 見送り | 書き込み型の KiCad MCP、JLCPCB 部品 MCP、easyeda2kicad、全自動設計スキル | — | 衝突するか、ネットワークで止まる | 採用しない |

1 位を kicad-cli にした理由は、KiCad 公式のエンジンそのもので、ほかのツールの多くもこれを内部で呼んでいるからです。2026 年 12 月時点の公式イメージの最新タグは `kicad/kicad:10.0.9` です（[Docker Hub kicad/kicad tags](https://hub.docker.com/v2/repositories/kicad/kicad/tags?page_size=15)）。このコンテナでも、Docker デーモンを使わずに registry-1.docker.io からレイヤを取り出し、chroot で kicad-cli を起動するところまで **36 秒** で動きました（展開後 約 2.6 GB）。KiCad 付属のデモ基板で試すと、`sch erc` と `pcb drc --schematic-parity` は JSON レポートを出し、違反があれば **exit 5** を返しました。所要時間は ERC・DRC とも約 5 秒、3D レンダー PNG は約 10 秒です。ガーバー、ドリル、部品位置ファイル（CPL）、BOM の出力もすべて成功しました（[KiCad 10.0 CLI リファレンス](https://docs.kicad.org/10.0/fr/cli/cli.html)）。ERC と DRC は、既定では違反があっても exit 0 を返します。検査の合否判定に使うには `--exit-code-violations` が必須です（[claudepluginhub: use-kicad-cli checks](https://www.claudepluginhub.com/commands/daisycatts-hardware-hardware/skills/use-kicad-cli/references/checks)）。

2 位の kicad-happy は、ハードウェア系の Claude Code 資産の中で群を抜いて実績があります（**★2,059**、awesome-claude-code に掲載されている唯一のハードウェア系ツール）。解析スクリプトは「pure Python 3.10+ with zero required dependencies… no KiCad installation needed」とされていて、KiCad 5〜10 のファイルを読めます（[aklofas/kicad-happy](https://github.com/aklofas/kicad-happy)、[awesome-claude-code](https://github.com/hesreallyhim/awesome-claude-code)）。kicad-cli の環境構築が失敗しても単独で動くので、保険としての価値が高いツールです。ただし、同梱の lcsc・jlcpcb・datasheets スキルは外部サイトに接続するので、このコンテナでは動かない前提で考えてください。また、オーディオ用の検出器はあるものの、D 級アンプ IC の放熱や小音量時の残留ノイズまで見られるかは README から判断できませんでした。調べたスキルはどれも、マイコンとセンサーの基板を前提に作られています。

3 位のデータシート読解は、方針（メーカー推奨回路をそのまま写す）と最も直結する道具です。pdf-mcp はツールが 5 つだけの小さな MIT ライセンスの MCP で、ページを PNG にして見せる `get_page_image` を持っています。そのため、表だけでなく効率・THD・熱ディレーティングのグラフや、推奨レイアウト図も読めます（[I-CAN-hack/pdf-mcp](https://github.com/I-CAN-hack/pdf-mcp)）。表の抽出は、すでに有効になっている Anthropic 公式の pdf スキルで足ります（[anthropics/skills](https://github.com/anthropics/skills)）。

4 位の SPICE は任意です。TPA3116D2 クラスの D 級アンプの出力 LC フィルタは受動部品だけの回路なので、メーカーの SPICE モデルがなくても、ngspice の AC 解析でピーキングや負荷を外したときの特性を検算できます。ltspice-mcp は ngspice にも対応し、`/plugin marketplace add cognitohazard/ltspice-mcp` で入ります。ただし作者自身が「Work in progress. Expect breaking changes」と書いています（[Cognitohazard/ltspice-mcp](https://github.com/Cognitohazard/ltspice-mcp)）。SPICEBridge は `pip install spicebridge` で入り、仕様を満たすかを PASS/FAIL で判定する機能もありますが、最終更新は 2026-04 です（[clanker-lover/spicebridge](https://github.com/clanker-lover/spicebridge)）。メーカー推奨の定数をそのまま使うなら、検算は必須ではありません。

## 書き込み型の MCP と部品検索の MCP を見送る理由

最大手の mixelpixx/KiCAD-MCP-Server は、**★3,939・263 ツール**で、KiCad 9/10 に対応し、Linux でも十分にテストされていて、`readonly` モードもあります（[mixelpixx/KiCAD-MCP-Server](https://github.com/mixelpixx/KiCAD-MCP-Server)）。それでも順位に入れなかったのは、このプロジェクトでは利点がほとんど活きないからです。この MCP の強みは回路図と基板の編集で、使えば「ユーザーが GUI で作図する」という役割分担と衝突します。読み取りだけなら kicad-cli と kicad-happy で足ります。さらに、未解決の Issue には「ファイル形式のバージョンを定数で固定している」（#672）、「電源シンボルで名前が付いたネットでサブシートのピンが孤立する」（#634）といった、ファイルを書き換える処理ならではの不具合が含まれます（[issues](https://github.com/mixelpixx/KiCAD-MCP-Server/issues)）。Seeed-Studio の MCP の README も「Use KiCad GUI for design work. Use this MCP server for analysis, validation」と勧めています（[Seeed-Studio/kicad-mcp-server](https://github.com/Seeed-Studio/kicad-mcp-server)）。IPC API を使う系統（kicad-pilot、Konnect-EDA など）はそもそも動きません。KiCad 9/10 の IPC API は起動中の GUI としか通信できないからです（[KiCad dev docs](https://dev-docs.kicad.org/en/apis-and-binding/ipc-api/for-addon-developers/)）。

JLCPCB 部品検索の MCP は、ネットワーク制限で全滅します。ititti-es/jlcparts-mcp、Eyalm321/jlcpcb-mcp、hulryung/jlcpcb-skill-mcp、peterb154/jlcpcb-search-mcp は、いずれも jlcpcb.com、wmsc.lcsc.com、jlcsearch.tscircuit.com、cdfer.github.io のどれかが必要です。実際に試したところ、どのホストもプロキシに「no rule allows host」で拒否されました。仮に接続できたとしても、元データの jlcparts は鮮度に問題があります。2026 年 11 月の時点で、在庫ありの行のうち **2 週間以内に確認されたものは 4%、1 か月以上前のものが 63%** でした（[ititti-es/jlcparts-mcp](https://github.com/ititti-es/jlcparts-mcp)）。また、LCSC の小売在庫と JLC の実装用在庫は別物です（[Eyalm321/jlcpcb-mcp](https://github.com/Eyalm321/jlcpcb-mcp)）。公式の JLCPCB Open API は審査制で、期限内に使える見込みは低いです（[api.jlcpcb.com](https://api.jlcpcb.com/)）。このプロジェクトは部品点数が少ないので、次の流れが最も確実です。Claude がデータシートと一般知識から候補の型番と LCSC 番号を挙げ、ユーザーが jlcpcb.com の部品ページで在庫と Basic/Extended の区分を確かめ、その番号を回路図の `LCSC` フィールドに固定します。許可リストに上のホストを足せば MCP も動きますが、作者 1 人・★1 桁のプロジェクトが多く、締切直前に依存先を増やす価値は小さいと判断します。

LCSC 番号から KiCad ライブラリを作る easyeda2kicad（★1,810）と JLC2KiCad_lib も、easyeda.com に接続できないので動きません（[uPesy/easyeda2kicad.py](https://github.com/uPesy/easyeda2kicad.py)）。これはむしろ方針と一致します。受動部品は KiCad 標準ライブラリを使い、アンプ IC のように標準ライブラリにない部品だけ、データシートの推奨ランドパターンから作ります。この作業は pypi.org から入る kipart（`pip install 'kipart[mcp]'`）とデータシート読解で進められます（[devbisme/kipart](https://github.com/devbisme/kipart)、[datasheet-to-symbol-lib](https://github.com/devbisme/datasheet-to-symbol-lib)）。作ったファイルは kicad-cli で読み込めるかを確かめます。EasyEDA 由来のフットプリントでも、いずれにしても寸法をデータシートと照合する必要があるので、使えないことによる損失は小さいです。

## BOM/CPL はユーザーの GUI で作り、Claude が CSV を検査する

JLCPCB 向けの BOM と CPL を作るツールで最も機能が多いのは Bouni/kicad-jlcpcb-tools です（**★2,190**、KiCad 10 対応、回転補正マネージャーつき）。ただし GUI プラグインで、standalone モードは開発中です（[Bouni/kicad-jlcpcb-tools](https://github.com/Bouni/kicad-jlcpcb-tools)）。ヘッドレスで動く候補として、Fabrication-Toolkit の CLI（[bennymeg/Fabrication-Toolkit](https://github.com/bennymeg/Fabrication-Toolkit)）と KiBot 1.9.1（[JLCPCB.kibot.yaml](https://github.com/INTI-CMNB/KiBot/blob/master/docs/samples/JLCPCB.kibot.yaml)）もあります。それでも役割分担に従い、**ユーザーが Bouni のプラグインで部品番号を割り当てて出力し、Claude は出てきた `BOM-*.csv` と `CPL-*.csv` を読んで検査する**形を推奨します。確認する項目は、LCSC 番号の抜け、裏面に置かれた部品、回転角、回路図と基板の部品が 1 対 1 で対応しているかです。理由は、どのツールでも回転補正が完璧ではないからです。Bouni にも「KiCad 8 で回転がすべてずれる」という報告があります（[Issue #456](https://www.github.com/Bouni/kicad-jlcpcb-tools/issues/456)）。最後の砦は、**JLCPCB の発注画面の部品配置プレビューを人が目で確かめること**で、これはどのツールでも省略できません。Claude 側でも、kicad-cli の `pcb export pos` と `sch export bom` から独立に CSV を作れます。ユーザーの出力と突き合わせれば、二重の確認になります。

CI まで組むなら、KiBot の GitHub Action（`INTI-CMNB/KiBot@v2_k10`）より、`container: kicad/kicad:10.0` で kicad-cli を直接呼ぶ数十行のワークフローを推奨します。依存が少なく、失敗したときに原因を追いやすいからです（[KiBot usage_with_ci_cd](https://raw.githubusercontent.com/INTI-CMNB/KiBot/master/docs/source/usage_with_ci_cd.rst)）。kicad-happy の GitHub Action（`aklofas/kicad-happy@v3`）を PR レビューに足すこともできます（[github-action.md](https://github.com/aklofas/kicad-happy/blob/main/github-action.md)）。ただし、4 日で終わる 2 層基板 1 枚の案件では CI は必須ではありません。Claude のセッション内の検査スクリプトで代わりが利きます。

## 最初の一歩：KiCad のバージョンを決め、検査環境を作る

最初の作業はツールの導入ではなく、**ユーザーの KiCad バージョンを確定させること**です。検査に使う kicad-cli のメジャーバージョンを、ユーザーの PC と一致させる必要があるからです。kicad-cli のイメージには 10.0 系と 9.0 系の両方があります（KiBot 側にも `kicad9_auto_full` があります。[kicad_auto](https://github.com/INTI-CMNB/kicad_auto)）。バージョンが確定したら、次の順に進めます。所要時間はおよそ半日です。

まず、セッション開始時に実行されるフック（SessionStart）を作ります。中身は `.claude/hooks/setup-kicad.sh` で、`CLAUDE_CODE_REMOTE=true` のときだけ動かし、処理は次の 3 つです。(1) auth.docker.io でトークンを取得し、`kicad/kicad:<ユーザーと同じバージョン>` の amd64 マニフェストとレイヤを registry-1.docker.io から取得して 1 つのディレクトリに展開する。(2) `/proc` と `/dev` をバインドマウントし、chroot で kicad-cli を呼ぶラッパーを作る。(3) `/usr/share/kicad/template/` にある `sym-lib-table` と `fp-lib-table` を `~/.config/kicad/<版>/` にコピーする。(3) を省くと、ライブラリが見つからないという偽の警告が DRC だけで 41 件出ることを実機で確認しました。このフックを `.claude/settings.json` に `async: true` で登録します。クラウドのセッションでは `~/.claude` 側の設定は読まれないので、必ずリポジトリ内に置く必要があります（[Claude Code Hooks reference](https://code.claude.com/docs/en/hooks)）。セッションごとに 36 秒と 2.6 GB の展開がかかるので、クラウド環境のセットアップスクリプトに移すかどうかは、ユーザーの承認を得て決めます。注意点が 1 つあります。単純な tar 展開ではレイヤ間の削除が反映されず、fontconfig のエラーが大量に出ました。出力自体には影響しませんでした。

次に、検査スクリプト `tools/review.sh` を作ります。中身は、`sch erc --format json --severity-all --exit-code-violations`、`pcb drc --format json --schematic-parity --exit-code-violations`、回路図の PDF 出力、基板の表面と裏面の `pcb render` PNG、`pcb export pos` と `sch export bom` です。出力は `build/` に置き、Claude が JSON の要約と画像を Read ツールで見て指摘します。並行して、`/plugin marketplace add aklofas/kicad-happy` → `/plugin install kicad-happy@kicad-happy` を実行します。`/plugin update` が新版を見つけない既知の問題があり、その場合はキャッシュを消して入れ直すと README に書かれています（[anthropics/claude-code#36317](https://github.com/anthropics/claude-code/issues/36317)）。さらに `.mcp.json` に `uvx --from git+https://github.com/I-CAN-hack/pdf-mcp.git pdf-mcp` を登録します。プラグインと MCP をこのクラウドコンテナで実際に起動する確認はまだしていないので、導入したらすぐに試運転します。12/15 にアンプ IC を選ぶ時点ではデータシート読解だけ使えれば十分なので、pdf-mcp を最優先にし、kicad-cli は 12/17 の作図開始までに整えれば間に合います。

ユーザーに確認すべき事項は次の表のとおりです。

| 確認事項 | なぜ必要か |
|---|---|
| KiCad のバージョン（例：10.0.9 か 9.0.x か）と OS | 検査用 kicad-cli のバージョンを合わせるため。KiCad 10 で保存したファイルは 9 で開けない |
| KiCad プロジェクトを `hardware/` に push する運用でよいか（作図中もこまめに push するか） | Claude はリポジトリ経由でしかファイルを読めないため |
| Bouni/kicad-jlcpcb-tools（GUI プラグイン）を使って BOM/CPL を出してくれるか | 部品番号の割り当てと JLC 形式での出力をユーザー側で行うため |
| データシート PDF を `docs/datasheets/` に置いてもらえるか | メーカーのサイトにこのコンテナから届くかは未検証のため |
| 部品の在庫確認（jlcpcb.com）をユーザーが目で行うか、許可リストに jlcpcb.com・jlcsearch.tscircuit.com 等を追加するか | 部品検索 MCP はネットワーク制限で動かないため |
| SessionStart フックとクラウド環境のセットアップスクリプトのどちらで kicad-cli を入れるか | 毎回 36 秒・2.6 GB の展開をどう扱うかを決めるため |
| GitHub Actions の CI を足すか（不要ならセッション内の検査だけ） | 締切までの作業量を増やさないため |

## 結論

この調査で分かったのは、ネットワーク制限がそのまま「Claude が担当すべき範囲」の線引きになっているということです。部品の在庫やライブラリの取得のように外部サイトへの接続が要る作業はユーザーの手元に残り、Claude はリポジトリ内のファイルを読む作業、つまり検査・計算・データシートとの照合に集中することになります。これは CLAUDE.md の役割分担や「独自の工夫は最小限」という方針と同じ形です。したがって、制限を回避するために許可リストを広げるより、この形を受け入れた方が 12/18 の発注は確実になります。

もう 1 つ見えてきたのは、オーディオや D 級アンプに特化した Claude 向けのスキルが 1 つも存在しないことです。グランドの分け方、バランス入力の受け方、ポップノイズ、小音量時の残留ノイズといった音質に直結する確認は、どのツールにも入っていません。そのため、優先順位 2 位の「小音量時の静けさ」は、ツールではなくデータシートの推奨レイアウトとの照合で守ることになります。pdf-mcp で推奨レイアウト図を画像として読み、kicad-cli でレンダーした基板画像と並べて Claude が比べる作業が、発注前チェックで最も価値の高い工程になるはずです。
