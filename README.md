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

## 今シーズンの追加大会・調査メモ

2026年12月6日（日本時間）更新。対象は **2026–2027シーズン**。
未追加候補を調査し、問題別の成績とチームごとの正解数・ペナルティを照合できた **16件（Division別）・延べ1127チーム** のJSONを追加しました。
元データは `sources/2026-2027/<地域>/<大会ID>/`、変換結果は `json/standings_<大会ID>.json` に保存しています。
取得日、出典URL、変換形式、本戦日・大会期間、保留理由は [imports.json](sources/2026-2027/imports.json) にも記録しています。
世界全体の網羅リストではありません。日付は原則として現地日付です。

### 追加済み

| 地域 | 大会ID | 収録チーム | 本戦日または大会期間 | 出典 |
| --- | --- | ---: | --- | --- |
| asia-pacific | `2026_yokohama` | 61 | 2026-12-06（本戦） | [順位表](https://icpcsec.firebaseapp.com/standings/) |
| asia-pacific | `2026_jakarta` | 80 | 2026-11-29（本戦） | [順位表](https://competition.binus.ac.id/icpc2026/final/) |
| europe | `2026_nwerc` | 139 | 2026-11-29 | [順位表](https://scoreboard.2026.nwerc.eu/) |
| northern-eurasia | `2026_ural` | 68 | 2026-11-14 | [順位表](https://nerc.icpc.global/archive/2026/ural/standings.html) |
| northern-eurasia | `2026_northwestern_russia` | 119 | 2026-11-14 | [順位表](https://nerc.itmo.ru/archive/2026/northern/standings.html) |
| northern-eurasia | `2026_kazakhstan` | 170 | 2026-11-14 | [順位表](https://nerc.itmo.ru/archive/2026/kazakhstan/standings.html) |
| northern-eurasia | `2026_belarus` | 60 | 2026-11-15（本戦） | [順位表](https://acm.bsu.by/contests/300/standings/) |
| northern-eurasia | `2026_southern_volga_russia` | 90 | 2026-11-10（本戦） | [順位表](https://contest.sgu.ru/2026/standings/main.json) |
| north-america | `2026_rocky_mountain_d1` | 38 | 2026-10-31 | [順位表](https://nacentral26.kattis.com/contests/nacentral26d1/standings/rocky-mountain/all) |
| north-america | `2026_mid_central_d1` | 37 | 2026-10-31 | [順位表](https://nacentral26.kattis.com/contests/nacentral26d1/standings/mid-central/all) |
| north-america | `2026_mid_atlantic_d1` | 64 | 2026-11-07 | [順位表](https://nasouth26.kattis.com/contests/nasouth26d1/standings/region/mid-atlantic-usa) |
| north-america | `2026_south_central_d1` | 41 | 2026-11-07 | [順位表](https://nasouth26.kattis.com/contests/nasouth26d1/standings/region/scusa) |
| north-america | `2026_southeast_d1` | 57 | 2026-11-07 | [順位表](https://nasouth26.kattis.com/contests/nasouth26d1/standings/region/southeast-usa) |
| north-america | `2026_mid_atlantic_d2` | 53 | 2026-11-07 | [順位表](https://nasouth26.kattis.com/contests/nasouth26d2/standings/region/mid-atlantic-usa) |
| north-america | `2026_south_central_d2` | 26 | 2026-11-07 | [順位表](https://nasouth26.kattis.com/contests/nasouth26d2/standings/region/scusa) |
| north-america | `2026_southeast_d2` | 24 | 2026-11-07 | [順位表](https://nasouth26.kattis.com/contests/nasouth26d2/standings/region/southeast-usa) |

JakartaとNWERCはDOMjudge形式の最終順位表です。カテゴリ表示をチーム名に含めず、順位欄が空白の同順位チームには直前の順位を引き継ぎます。
チーム別の合計に加え、問題別の正解チーム数を原HTMLのサマリーと照合しています。
Jakartaの会場はBINUS University Anggrek Campus、NWERCはKarlsruhe Institute of Technologyです。
日付の根拠は [Jakarta公式Rundown](https://competition.binus.ac.id/icpc2026/index/rundown) と [NWERC公式日程](https://2026.nwerc.eu/schedule) です。2026年12月6日にJakartaの本戦を11月29日10:00–15:00（GMT+7）と確認しました。大会期間は11月28–30日です。

北米はKattisの地域フィルターを使い、合同大会の全体表を複数地域として重複収録しないよう分けています。
Mid-CentralとRocky MountainはCentral DivisionのD1、South Central・Southeast・Mid-AtlanticはSouth DivisionのD1・D2です。
各JSONにはフィルター適用後の表示順位を保存しました。Central D1は計75チーム、South D1は計162チーム、South D2は計103チームです。
South D2の大会登録数108チームとの差分5チームは、今回取得した3地域のフィルター表に含まれません。地域未確認のチームを推測して配分していません。
開催日は [Mid-Central](https://mc.na.icpc.global/)、[Rocky Mountain](https://rm.na.icpc.global/)、[Southeast](https://se.na.icpc.global/) および [北米の開催案内](https://sas.codeforces.com/blog/entry/158366?mobile=true) によります。

北ユーラシアのNERC順位表は正解時刻が「分:秒」なので、分未満を切り捨てて合計と照合しています。
Ural・Kazakhstanの `*`、BelarusのGuest team、Southern and Volga Russiaの `unranked` は除外し、残したチームの原順位は保持しています（そのため順位に欠番があります）。
NERC形式の末尾の `Accepted` 集計にはチーム別セルと差分があります（UralのH: セル25 / 集計26、Northwestern RussiaのD: 110 / 111、N: 114 / 116）。JSONはチーム別の確定セルを使い、全チームの正解数・ペナルティとの一致を検証しています。末尾集計を正解チーム数として代用していません。Kazakhstanの末尾集計はチーム別の正解数と一致します。
Northwestern RussiaとKazakhstanは `nerc.icpc.global` で取得が途中停止したため、公式ページでも使われる `nerc.itmo.ru` の同じアーカイブから全HTMLを取得しました。
Kazakhstanの原HTMLはWindows-1251で、そのまま保存し、変換時にHTMLの文字コード指定を読み取ります。

開催情報は [Ural](https://nerc.icpc.global/subregions/ural.html)、[Northwestern Russia](https://nerc.icpc.global/subregions/northern.html)、[Kazakhstan](https://nerc.icpc.global/subregions/kazakhstan.html)、[Belarus](https://nerc.icpc.global/subregions/western.html)、[Southern and Volga Russia主催サイト](https://contest.sgu.ru/2026/) によります。
2026年12月6日、Belarusの本戦日は[Codeforces Gym 106840の大会紹介](https://codeforces.com/gym/106840)で11月15日と確認しました。同ページのOfficial resultsは保存済みの公式順位表と同じURLを指し、順位表ヘッダーも11月15日です。地域一覧の11月14日よりこちらを採用します。Replayには公式参加60チームを既に収録しており、Gymでの練習・バーチャル参加の順位表を本戦結果として置き換えません。
Southern and Volga Russiaは[サラトフ大の公式日程](https://contest.sgu.ru/2026/schedule)で11月10日の本戦（Основной тур соревнований）を確認しました。出典を同大会ディレクトリの `schedule.html` に保存しています。11月8–10日の大会期間とは区別し、Replayの開催日には11月10日を使います。

### 再生成と検証

北米は `tools/convert_scoreboard.py kattis`、横浜は `tools/yokohama.py --year 2026`、その他の今回追加大会は `tools/convert_regional.py` を使います。
DOMjudgeは `domjudge`、NERCは `nerc`、Belarusは `irunner`、Southern and Volga Russiaの順位表JSONは `sgu` を指定します。
入力・出力の対応と形式は `imports.json` にあります。

```bash
python3 tools/convert_regional.py domjudge sources/2026-2027/asia-pacific/2026_jakarta/scoreboard.html json/standings_2026_jakarta.json
python3 tools/convert_regional.py nerc sources/2026-2027/northern-eurasia/2026_ural/scoreboard.html json/standings_2026_ural.json
python3 tools/convert_scoreboard.py kattis sources/2026-2027/north-america/2026_mid_central_d1/scoreboard.html json/standings_2026_mid_central_d1.json
python3 -B tools/test_converters.py
```

検証では16件の再生成・原表とのチーム別集計照合、既存North Central形式との互換性、同順位、凍結・未確定セル・途中で切れたHTML・不完全なチーム行の拒否を確認します。
Replayへの反映には、冒頭の手順どおりReplay側へのJSONコピーと大会登録が必要です。

### 保留中

| 大会 | 開催日（2026年） | 現状・追加に必要なもの |
| --- | --- | --- |
| Moscow / `2026_moscow` | 11月7日 | [全119チームの順位表](https://new.contest.yandex.ru/contests/102785/leaderboard?page=1&pageSize=200)を保存済み。正解時刻を分未満切り捨てで集計すると、1位は1396分となり公式1402分に一致しません。公式の時間集計方式を再現する対応が必要で、正解時刻や合計値を合わせるための補正はしていません。 |
| Mid-Central D2 / `2026_mid_central_d2` | 10月31日 | [Kattis](https://nacentral26.kattis.com/contests/nacentral26d2/standings/)を保存済み。`Unfinalized results! / Scoreboard frozen`、終了前60分の凍結が残り、pendingが38セルあります。確定表が必要です。 |
| Southern California / `2026_southern_california` | 11月7日 | [公式修正版最終順位表](https://scl.na.icpc.global/2026-2027-final-scoreboard/)は62チーム。順位・所属・正解数・時:分:秒の合計時間のみで問題別成績がないため、詳細表が必要です。 |
| Indonesia National Contest / `2026_indonesia_national` | 10月24–25日（登録上の大会期間） | [ICPC公式順位](https://icpc.global/regionals/finder/Jakarta-National-2027/standings)は713件。問題別成績を確認できていないため保留。 |

### 横浜2026：凍結解除後の最終順位表

2026年12月6日16:48（日本時間）に[公式順位表](https://icpcsec.firebaseapp.com/standings/)をブラウザで描画して保存しました。
元データは `sources/2026-2027/asia-pacific/2026_yokohama/scoreboard.html`、出力は `json/standings_2026_yokohama.json` です。
61チーム・13問、競技300分・誤答20分。残り0:00:00、未確定セルなしを確認しました。

| 順位 | チーム | 大学 | 正解数 | ペナルティ |
| --- | --- | --- | ---: | ---: |
| 1 | yawn at the top | The University of Osaka | 10 | 1298 |
| 2 | bogosort | Kyoto University | 10 | 1327 |
| 3 | polyrhythm | Kyoto University | 10 | 1378 |
| 4 | Phantasm | Institute of Science Tokyo | 9 | 1110 |
| 5 | u_u ..zZZ | The University of Tokyo | 9 | 1110 |

全チームの正解数・ペナルティを照合し、13問すべての正解・提出チーム数をHTML末尾のサマリーと照合しました。
正解数・総ペナルティが同じ場合に最終正解時刻で比較すると、61チームすべての表示順位と一致します。
Replay側も `tieBreakOnLastSolve: true` を設定します（4位・5位は9問・1110分で同点）。

```bash
python3 tools/yokohama.py --year 2026
python3 -B tools/test_converters.py
```

引数なしの既定は2025年です。`--input PATH` / `--output PATH` で変更できます。
2025年の保存済みHTMLからも既存JSONと同一内容を再生成できることを確認しています。
変換は競技終了を確認できないHTMLと未確定セルを拒否し、チーム別・問題別集計を検証してから出力します。

公式日程・取得情報は同ディレクトリの `schedule.html` と [metadata.json](sources/2026-2027/asia-pacific/2026_yokohama/metadata.json) に保存しています。
`snapshots/2026-12-06T042750Z/` は13:27時点の凍結中の比較資料です。最終JSONは `snapshots/2026-12-06T074845Z/` の取得結果を使います。
Replayでは大会ID `2026_yokohama`、シーズン `2026–2027`、地域 `asia-pacific`、`heldOn: "2026-12-06"` とし、Asia Pacificの今シーズンの先頭に並べます。

### 直近の再確認日程

12月5日時点で本戦終了を確認できない大会は、上の追加候補に含めていません。

| 大会 | 開催予定 | 出典・メモ |
| --- | --- | --- |
| Danang | 2026年12月10–11日 | [APAC公式の地域大会一覧](https://apac.icpc.global/regionals/) |
| Yunlin | 2026年12月12–14日 | [APAC公式の地域大会一覧](https://apac.icpc.global/regionals/)。今年はTaichungではなくYunlin。 |
| Northern Eurasia Finals | 2026年12月11–13日 | [公式地域大会日程](https://nerc.icpc.global/subregions/index.html)。各RegionalとFinalsは別大会。 |
| SEERC | 2026年12月11–13日、本戦は12月13日 | [公式サイト](https://seerc.euc.icpc.global/)。Thessaloniki / Kyiv。[Thessaloniki会場の公式日程](https://seerc.euc.icpc.global/home-2026/schedule/)では本戦は12月13日10:00–15:00（ギリシャ時間）。 |
| SWERC | 2026年12月18–20日、本戦は12月20日 | [Lyon会場の予定表](https://swerc.eu/2026/lyon/)（暫定日程）。 |
| CERC 2026 | **2027年1月8–10日** | [公式サイト](https://cerc26.ii.uni.wroc.pl/)。Wrocław。大会名は2026だが開催は翌年、今シーズンに属する。 |

Asia Eastは[XCPCIOの第51回データディレクトリ](https://github.com/xcpcio/board-data/tree/main/data/icpc/51st)も確認しました。
確認時点で収録されているRegional本戦の5会場（西安・成都・武漢・南京・瀋陽）はすべて追加済みです。
同階層の `*-warmup` と `*-invitational` はRegional本戦の未追加会場として数えていません。
