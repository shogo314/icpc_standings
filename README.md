# icpc_standings

## ディレクトリ構成

- `sources/<シーズン>/<地域>/<大会ID>/` に、取得した順位表と転記データを大会ごとに置きます。
- `json/standings_<大会ID>.json` は変換済みの順位表です。ICPC Replayはこの形式のファイルを取り込みます。
- `tools/` に現行のJSON変換スクリプト、`tools/legacy/` に過去の順位表形式向けのスクリプトを置きます。

シーズンは開催年と分けて `2026-2027` のように書きます。地域名には `asia-pacific` や `europe` などを使い、World Finalsは `world-finals` に置きます。大会IDの年は大会名の年に合わせます。たとえば2025年のWorld Finalsは `sources/2024-2025/world-finals/2025_world_finals/` です。

順位表HTMLは `scoreboard.html`、画像は `scoreboard.png`、手で転記したTSVは `standings.tsv` とします。画像と転記データが両方ある場合は、同じ大会のディレクトリに置きます。

## Seoul順位表の更新

2026年の公式最終順位表は、埋め込みJSONを含むHTMLをそのまま保存できます。

```bash
curl -L --fail https://static.icpckorea.net/2026/regional/scoreboard/ -o sources/2026-2027/asia-pacific/2026_seoul/scoreboard.html
```

旧形式の順位表はブラウザで開き、チーム行が表示された状態のHTMLを保存します。
旧形式ではJavaScript描画前のページソースだけでは変換できません。
開催中・凍結中のHTMLは、その時点の公開状況を表し、最終結果とは限りません。

```bash
python3 tools/seoul.py
```

`json/standings_2026_seoul.json` を生成します。別年度は `--year 2025`、
入力・出力先の変更は `--input PATH` / `--output PATH` で指定できます。
問題数はHTMLから読み取り、各チームの正解数・ペナルティと照合してから出力します。
BeautifulSoup4が必要です。

ICPC Replayに反映するには、生成したJSONをReplayリポジトリの `public/json/` にコピーします。新しい大会の登録方法は [ICPC ReplayのREADME](https://github.com/shogo314/icpc-replay#順位表データを更新する) を参照してください。

## Manila 2025順位表

公式の最終順位表画像と転記TSVは `sources/2025-2026/asia-pacific/2025_manila/` の
`scoreboard.png` と `standings.tsv` です。
出典: https://icpc.ateneo.edu/rankings.html
画像: https://icpc.ateneo.edu/images/finalscoreboard.png

```bash
python3 tools/manila.py
```

37チームの総正解数・総ペナルティと、画像下部の問題別正解数・誤答数・最初の正解時刻を照合し、
`json/standings_2025_manila.json` を生成します。
TSVの `Results` は `A=2` が2分・1回目で正解、`C=269/2` が269分・2回目で正解、
`B=-1` が未正解・誤答1回を表します。正解した問題のJSONの `Penalty` は試行数から1を引いた値です。
誤答した個々の時刻は原画像に含まれません。

## 2026–2027シーズンの順位表

下表の元データは `sources/2026-2027/<地域>/<大会ID>/` に置いています。取得日は2026年11月26日です。

| 地域 | 大会ID | 収録チーム | 出典 |
| --- | --- | ---: | --- |
| Asia Pacific | `2026_south_pacific` | 13 | [South Pacific Regional Finalの公式報告書](https://sppcontests.org/wp-content/uploads/2026/10/report_2026.pdf) |
| Latin America | `2026_brazil_first_phase` | 1,976 | [Brazil First Phase最終順位表](https://scorelatam.naquadah.com.br/subbr-2026/index.html) |
| Latin America | `2026_latin_america` | 528 | [Latin America Regional Finals最終順位表](https://scorelatam.naquadah.com.br/latam-2026/index.html) |
| North America | `2026_east_central` | 98 | [East Central最終順位表](https://east.na.icpc.global/scoreboard/2026/eastdiv/index_East%20Central%20NA.html) |
| North America | `2026_greater_new_york` | 66 | [Greater New York最終順位表](https://east.na.icpc.global/scoreboard/2026/eastdiv/index_Greater%20New%20York.html) |
| North America | `2026_north_central` | 69 | [Kattisの全会場最終順位表](https://ncna26.kattis.com/contests/ncna26/standings/all) |
| North America | `2026_northeast` | 94 | [Northeast最終順位表](https://east.na.icpc.global/scoreboard/2026/eastdiv/index_Northeast%20NA.html) |
| North America | `2026_pacific_northwest_d1` | 50 | [Pacific Northwest D1最終順位表](https://pnw.na.icpc.global/scoreboard/2026/real/index_D1.html) |
| North America | `2026_pacific_northwest_d2` | 74 | [Pacific Northwest D2最終順位表](https://pnw.na.icpc.global/scoreboard/2026/real/index_D2.html) |
| Northern Eurasia | `2026_uzbekistan` | 80 | [Uzbekistan Regional最終順位表](https://opentrains.opencup.org/uz2026res) |

`tools/convert_scoreboard.py` で各チームの正解数・ペナルティを元の順位表と照合してからJSONを生成します。北米は順位表の形式に応じて `pc2` または `kattis`、中南米は `moj`、ウズベキスタンは `opentrains`、南太平洋は `tsv` を指定します。中南米のJSONには公式順位が付いたチームを収録しています。Pacific NorthwestはD1とD2で問題セットが異なるため、別のJSONです。

North Centralの `scoreboard.html` は、ブラウザーで全会場の最終順位表を表示して保存したHTMLから、順位表部分だけを抜き出したものです。変換は `python3 tools/convert_scoreboard.py kattis sources/2026-2027/north-america/2026_north_central/scoreboard.html json/standings_2026_north_central.json` で再実行できます。

南太平洋の `scoreboard.jpg` は公式報告書4ページ目の順位表画像（図11）を抽出したものです。転記TSVの問題ごとのセルは、正解なら「試行数/正解分」、未正解なら「誤答数/-」、未提出なら空欄です。チーム別の集計に加え、問題別の正解数・誤答数・最初の正解時刻を画像と照合しました。

中南米合同大会の公式表には開催概要の300分を過ぎた正解が3件あります。表の時刻と総ペナルティを保持し、順位推移は最後の正解が記録された352分まで表示できるようにしています。

```bash
python3 tools/convert_scoreboard.py moj sources/2026-2027/latin-america/2026_latin_america/scoreboard.html json/standings_2026_latin_america.json --duration 352
```

### Asia East（XCPCIO）

2026年11月26日に取得した [XCPCIOの第51回大会データ](https://github.com/xcpcio/board-data/tree/5f4336942a91a5ec1bc0b003a7c1d34bed5ab7b8/data/icpc/51st) を使います。元データは `sources/2026-2027/asia-east/<大会ID>/` にあります。

| 大会 | 大会ID | 公式参加チーム | 公開順位表 |
| --- | --- | ---: | --- |
| 西安 | `2026_xian` | 402 | [XCPCIO](https://board.xcpcio.com/icpc/51st/xian?group=official) |
| 成都 | `2026_chengdu` | 319 | [XCPCIO](https://board.xcpcio.com/icpc/51st/chengdu?group=official) |
| 武漢 | `2026_wuhan` | 369 | [XCPCIO](https://board.xcpcio.com/icpc/51st/wuhan?group=official) |
| 南京 | `2026_nanjing` | 332 | [XCPCIO](https://board.xcpcio.com/icpc/51st/nanjing?group=official) |
| 瀋陽 | `2026_shenyang` | 401 | [XCPCIO](https://board.xcpcio.com/icpc/51st/shenyang?group=official) |

`config.json`、`organizations.json`、`run.json` は取得したデータです。`team.json` には順位表に使うチームID・チーム名・所属ID・参加区分を保存しています。変換済みJSONは公式参加チームのみを対象にしています。

提出ログから各問題の最初の正解と、それまでにペナルティ対象となった誤答を集計します。正解時刻は分未満を切り捨て、正解数、総ペナルティ、最後の正解時刻で順位を決めます。同じ3項目なら同順位です。

```bash
python3 tools/convert_xcpcio.py sources/2026-2027/asia-east/2026_xian json/standings_2026_xian.json
```
