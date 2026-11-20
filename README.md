# icpc_standings

## Seoul順位表の更新

2026年の公式最終順位表は、埋め込みJSONを含むHTMLをそのまま保存できます。

```bash
curl -L --fail https://static.icpckorea.net/2026/regional/scoreboard/ -o 'html/2026 ICPC Asia Seoul Regional.html'
```

旧形式の順位表はブラウザで開き、チーム行が表示された状態のHTMLを保存します。
旧形式ではJavaScript描画前のページソースだけでは変換できません。
開催中・凍結中のHTMLは、その時点の公開状況を表し、最終結果とは限りません。

```bash
python3 seoul.py
```

`json/standings_2026_seoul.json` を生成します。別年度は `--year 2025`、
入力・出力先の変更は `--input PATH` / `--output PATH` で指定できます。
問題数はHTMLから読み取り、各チームの正解数・ペナルティと照合してから出力します。
BeautifulSoup4が必要です。

ICPC Replayへの反映は、Replayリポジトリで以下を実行します。

```bash
python3 tools/import_seoul.py --year 2026
npm run build
```

JSONの生成・コピーと、大会一覧への登録まで行います。更新後は差分を確認してコミット・pushしてください。

## Manila 2025順位表

公式の最終順位表画像を `images/2025_manila_finalscoreboard.png` に保存し、
`transcriptions/manila_2025.tsv` に転記しています。
出典: https://icpc.ateneo.edu/rankings.html
画像: https://icpc.ateneo.edu/images/finalscoreboard.png

```bash
python3 manila.py
```

37チームの総正解数・総ペナルティと、画像下部の問題別正解数・誤答数・最初の正解時刻を照合し、
`json/standings_2025_manila.json` を生成します。
TSVの `Results` は `A=2` が2分・1回目で正解、`C=269/2` が269分・2回目で正解、
`B=-1` が未正解・誤答1回を表します。正解した問題のJSONの `Penalty` は試行数から1を引いた値です。
誤答した個々の時刻は原画像に含まれません。
