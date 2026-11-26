"""公式最終順位表画像から転記したTSVを検証し、Replay形式に変換する。"""

import argparse
import csv
import json
from pathlib import Path
from string import ascii_uppercase


def convert(source):
    problems = list(ascii_uppercase[:13])
    standings = []
    accepted = dict.fromkeys(problems, 0)
    rejected = dict.fromkeys(problems, 0)
    first = dict.fromkeys(problems, None)
    with source.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file, delimiter="\t"):
            rank, score, penalty = (int(row[k]) for k in ["Rank", "Score", "Penalty"])
            results = {}
            for cell in row["Results"].split():
                problem, value = cell.split("=")
                assert problem in problems and problem not in results, (rank, cell)
                if value.startswith("-"):
                    elapsed, solved, wrong = 0, 0, -int(value)
                    assert wrong > 0, (rank, cell)
                else:
                    pieces = value.split("/")
                    elapsed, solved = int(pieces[0]), 1
                    tries = int(pieces[1]) if len(pieces) == 2 else 1
                    assert tries >= 1 and 0 <= elapsed <= 300, (rank, cell)
                    wrong = tries - 1
                    accepted[problem] += 1
                    first[problem] = elapsed if first[problem] is None else min(first[problem], elapsed)
                rejected[problem] += wrong
                results[problem] = {"Elapsed": elapsed, "Score": solved, "Penalty": wrong}
            assert score == sum(r["Score"] for r in results.values()), (rank, "score")
            total = sum(r["Elapsed"] + 20 * r["Penalty"] for r in results.values() if r["Score"])
            assert penalty == total, (rank, penalty, total)
            standings.append({
                "Rank": rank,
                "TotalResult": {"Score": score, "Penalty": penalty},
                "TeamName": row["TeamName"],
                "University": row["University"],
                "TaskResults": results,
            })
    # 画像最下部のSUMMARYも照合し、時刻と試行数の転記誤りを検出する。
    assert len(standings) == 37
    assert [r["Rank"] for r in standings] == list(range(1, 38))
    assert len({r["TeamName"] for r in standings}) == 37
    assert sum(r["TotalResult"]["Score"] for r in standings) == 232
    assert list(accepted.values()) == [37, 0, 3, 10, 28, 9, 37, 24, 13, 20, 1, 33, 17], accepted
    assert list(rejected.values()) == [1, 8, 21, 5, 29, 19, 28, 90, 9, 59, 3, 68, 24], rejected
    assert list(first.values()) == [2, None, 251, 131, 17, 58, 12, 43, 31, 57, 172, 11, 53], first
    return {
        "ContestData": {"UnitTime": "minute", "Penalty": 20, "Duration": 300, "TaskInfo": problems},
        "StandingsData": standings,
    }


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    source = root / "sources" / "2025-2026" / "asia-pacific" / "2025_manila" / "standings.tsv"
    parser.add_argument("--input", type=Path, default=source)
    parser.add_argument("--output", type=Path, default=root / "json" / "standings_2025_manila.json")
    args = parser.parse_args()
    data = convert(args.input)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")
    print("37チームの正解数・ペナルティと、13問の集計・最初の正解時刻を照合しました。")


if __name__ == "__main__":
    main()
