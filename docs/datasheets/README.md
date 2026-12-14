# データシート

このリポジトリは公開なので、メーカーの PDF はコミットしない（`.gitignore` で除外）。
必要なときは、下の URL から取得してこのフォルダに置く。

| ファイル名 | 内容 | 入手先 |
|---|---|---|
| tpa3128d2.pdf | TPA3128D2 データシート（SLOS941C） | https://www.ti.com/lit/ds/symlink/tpa3128d2.pdf |
| slou457.pdf | TPA3128D2EVM ユーザーガイド（推奨回路・レイアウト・BOM） | https://www.ti.com/lit/pdf/slou457 |
| tpa3116d2.pdf | TPA3116D2/TPA3118D2/TPA3130D2 データシート（SLOS708G、予備 IC 用） | https://www.ti.com/lit/ds/symlink/tpa3116d2.pdf |
| tps3808.pdf | TPS3808 データシート（ポップ音対策のリセット IC） | https://www.ti.com/lit/ds/symlink/tps3808.pdf |

取得例（Git Bash）：

```sh
cd docs/datasheets
curl -sSLO https://www.ti.com/lit/ds/symlink/tpa3128d2.pdf
```
