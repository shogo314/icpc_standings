"""DOMjudge・北ユーラシアの公開最終順位表をReplay形式に変換する。"""

import argparse
import json
from pathlib import Path
import re

from bs4 import BeautifulSoup

from convert_scoreboard import (
    opentrains_cell, problem_results, result, team, text, unique_team_names, verify,
)


def split_team(label):
    university, name = label.split(": ", 1)
    # 末尾の選手名だけを取り除き、チーム名中の括弧は残す。
    if name.endswith(")") and " (" in name:
        name = name.rsplit(" (", 1)[0]
    return university, name


def domjudge_cell(cell):
    correct = cell.select_one(".score_correct")
    incorrect = cell.select_one(".score_incorrect")
    if correct is not None:
        match = re.fullmatch(r"(\d+) (\d+) tr(?:y|ies)", text(correct))
        if match and int(match[2]) >= 1:
            return result(int(match[1]), 1, int(match[2]) - 1)
    elif incorrect is not None:
        match = re.fullmatch(r"(\d+) tr(?:y|ies)", text(incorrect))
        if match:
            return result(0, 0, int(match[1]))
    elif not text(cell) and not cell.select_one(".score_pending"):
        return None
    raise ValueError(f"DOMjudgeの未確定または不明なセル: {cell}")


def parse_domjudge(soup):
    table = soup.select_one("table.main-scoreboard")
    if table is None or "final standings" not in text(soup).lower():
        raise ValueError("DOMjudgeの最終順位表ではありません")
    problems = [text(cell) for cell in table.select("thead th[data-problem-id]")]
    rows = {}
    previous_rank = None
    previous_total = None
    for row in table.select("tbody > tr[data-team-id]"):
        key = row["data-team-id"]
        if key in rows:
            raise ValueError(f"チームID重複: {key}")
        rank = text(row.select_one(".rank"))
        score, penalty = text(row.select_one(".scorenc")), text(row.select_one(".scorett"))
        if rank:
            previous_rank = int(rank)
        elif previous_rank is None or (score, penalty) != previous_total:
            raise ValueError("同順位の空欄を直前の順位に対応づけられません")
        previous_total = score, penalty
        university = text(row.select_one(".scoretn .univ"))
        rows[key] = team(
            previous_rank, row["data-team-name"], university, score, penalty,
            problem_results(problems, row.select("td.score_cell"), domjudge_cell),
        )
    # 問題別集計を、原HTMLの末尾にあるサマリーとも照合する。
    summary = table.select("td .submcorrect")
    if len(summary) != len(problems):
        raise ValueError("DOMjudgeのサマリーが不完全です")
    for problem, count in zip(problems, summary, strict=True):
        solved = sum(entry["TaskResults"].get(problem, {}).get("Score", 0) for entry in rows.values())
        if solved != int(text(count)):
            raise ValueError(f"{problem}の正解チーム数がサマリーと一致しません")
    return problems, rows


def nerc_cell(cell):
    value = text(cell)
    if not value or value == ".":
        return None
    if re.fullmatch(r"-\d+", value):
        return result(0, 0, int(value[1:]))
    match = re.fullmatch(r"\+(\d*)\s*(\d+):([0-5]\d)", value)
    if not match:
        raise ValueError(f"NERCの未確定または不明なセル: {value}")
    wrong, minutes, _seconds = match.groups()
    return result(int(minutes), 1, int(wrong or 0))


def parse_nerc(soup):
    if not re.search(r"status:\s*over", text(soup)):
        raise ValueError("NERC順位表が終了状態ではありません")
    table = soup.select_one("table.standings")
    if table is None:
        raise ValueError("NERC順位表のHTMLが不完全です")
    problems = [text(cell) for cell in table.select("th.problem")]
    rows = {}
    for row in table.select("tbody > tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < len(problems) + 4 or row.select_one("td.penalty") is None:
            raise ValueError("NERC順位表に不完全なチーム行があります")
        label = text(cells[1])
        results = problem_results(problems, cells[2:2 + len(problems)], nerc_cell)
        # * は順位外の参加者。所属のないゲストチームも含む。
        if label.startswith("*"):
            continue
        university, name = split_team(label)
        score = row.select_one("td.penalty").find_previous_sibling("td")
        rows[str(len(rows) + 1)] = team(
            text(cells[0]), name, university, text(score), text(row.select_one("td.penalty")), results,
        )
    return problems, rows


def parse_irunner(soup):
    # iRunnerは取得時の言語によって終了メッセージが異なる。
    if not any(marker in text(soup) for marker in ("The contest is over", "Соревнование окончено")):
        raise ValueError("iRunner順位表が終了状態ではありません")
    table = soup.select_one("table.ir-contest-standings")
    header = table.select_one("thead tr").find_all("th", recursive=False)
    problems = [text(cell.find("span")) for cell in header[2:-2]]
    rows = {}
    for row in table.select("tbody > tr"):
        cells = row.find_all("td", recursive=False)
        label = "".join(cells[1].find_all(string=True, recursive=False)).strip()
        if label.startswith("*"):
            continue
        university, name = label.split(": ", 1)
        rows[str(len(rows) + 1)] = team(
            text(cells[0]), name, university, text(cells[-2]), text(cells[-1]),
            problem_results(problems, cells[2:-2], lambda cell: opentrains_cell(
                BeautifulSoup(str(cell).replace("−", "-"), "html.parser")
            )),
        )
    return problems, rows


def parse_sgu(data):
    if data["scoring"] != "icpc" or data["contest_time"] != "Соревнование закончено":
        raise ValueError("SGUの終了後ICPC順位表ではありません")
    problems = [entry["code"] for entry in data["problems"]]
    rows = {}
    for row in data["rows"]:
        if row["status"] == "unranked":
            continue
        if row["status"] != "ranked":
            raise ValueError(f"不明な参加区分: {row['status']}")
        key = str(row["external_team_id"])
        if key in rows:
            raise ValueError(f"チームID重複: {key}")
        if [cell["problem_code"] for cell in row["cells"]] != problems:
            raise ValueError("SGUの問題列が一致しません")
        results = {}
        for cell in row["cells"]:
            if cell["status"] == "unattempted":
                continue
            value = cell["text"] + (" " + cell["time"] if "time" in cell else "")
            if cell["status"] not in {"solved", "rejected"}:
                raise ValueError(f"未確定判定: {cell}")
            results[cell["problem_code"]] = opentrains_cell(BeautifulSoup(value, "html.parser"))
        # 元の所属欄はチーム番号まで含むので、番号を取り除く。
        university = re.sub(r" #\d+$", "", row["institution_name"])
        rows[key] = team(row["rank"], row["team_name"], university, row["solved"], row["penalty"], results)
    return problems, rows


def main():
    formats = {"domjudge": parse_domjudge, "nerc": parse_nerc, "irunner": parse_irunner,
               "sgu": parse_sgu}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("format", choices=formats)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    raw = args.input.read_bytes()
    if args.format == "nerc" and b"</html>" not in raw.lower():
        raise ValueError("NERC順位表のHTMLが途中で切れています")
    source = json.loads(raw) if args.format == "sgu" else BeautifulSoup(raw, "html.parser")
    problems, rows = formats[args.format](source)
    verify(problems, list(rows.values()), 300)
    unique_team_names(rows)
    data = {
        "ContestData": {"UnitTime": "minute", "Penalty": 20, "Duration": 300, "TaskInfo": problems},
        "StandingsData": list(rows.values()),
    }
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")
    print(f"{args.output.name}: {len(rows)}チーム・{len(problems)}問")


if __name__ == "__main__":
    main()
