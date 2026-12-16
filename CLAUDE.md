# CLAUDE.md

このファイルは、このリポジトリで作業する Claude Code へのガイドです。

## プロジェクト概要

YAMAHA NS-B210 を自宅で PC スピーカーとして鳴らすための、アンプボックスの自作プロジェクト。
PC → TRN BlackPearl（USB DAC）の 4.4mm バランス出力 → 自作アンプ（約20W×2ch、DC24V ACアダプタ電源）→ NS-B210。

- 仕様・決定事項：`docs/spec.md`（作業前に必ず読む）
- 箱の入出力・箱の中の配線・パネルの穴・ケースの GND：`docs/wiring.md`
- 工程表：`docs/schedule.md`
- 使う道具・使わない道具：`docs/claude-tooling.md`（ERC/DRC・データシート・BOM 検査の前に必ず読む）
- タスク：GitHub Issue

## 優先順位

1. 確実に完成させ、毎日使えること
2. 音質（特に小音量時の静けさ）

## 期限

- 12/18 JLCPCB に基板＋実装を発注
- 12/24 までに部品をすべて揃える
- 冬休み（12/25〜1/4）中に完成

## ディレクトリ構成

- `docs/` 仕様書・工程表・道具の運用ルール
- （予定）`docs/datasheets/` データシート PDF
- `hardware/` KiCad プロジェクト（回路図は Claude が `gen_sch.py` で生成、説明は `hardware/README.md`）・ライブラリ（`hardware/lib/`、使い方は `hardware/lib/README.md`）
- `reports/`・`research_notes/` 調査レポートとその元メモ

## 役割分担

- Claude：回路構成、部品表（JLCPCB 部品番号つき）、KiCad ライブラリ、回路図（ユーザーの依頼で 12/15 に生成）、基板の外形・部品配置・配線（ユーザーの依頼で 12/15 に生成）、レビュー
- ユーザー：基板の目視確認（必要なら KiCad で手直し）、最終判断、発注、組み立て

## 作業ルール

- 回答・コミットメッセージ・ドキュメントは日本語で記述する
- 決定事項が変わったら `docs/spec.md` を更新する
- 表面実装部品は JLCPCB の在庫品から選ぶ
- メーカー推奨回路・推奨レイアウトに従い、独自の工夫は最小限にする
- 変更は小さな単位でコミットする
- `amp.kicad_pcb` は `hardware/gen_pcb.py` の出力（外形・部品配置・配線・ベタ・GND ビア・禁止領域・線幅の決まり）。直すときは生成スクリプトを直して作り直す。ユーザーが GUI で基板を編集し始めたら、以後は生成し直さない（上書きになる）。そのあとの回路図の変更は KiCad の「回路図から基板を更新」で反映する
- `amp.kicad_sch` は `hardware/gen_sch.py` の出力なので、直すときは生成スクリプトを直して作り直す。ユーザーが GUI で回路図を編集し始めたら、以後は生成し直さない（上書きになる）
- JLCPCB の在庫・LCSC 番号は推測で断定しない。**Claude が JLCPCB 公式の部品検索 API で確認する**（手順は `docs/claude-tooling.md`）。ユーザーに確認作業を回さない
