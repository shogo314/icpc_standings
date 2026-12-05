"""公開最終順位表をICPC Replay用のJSONに変換する。"""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re

from bs4 import BeautifulSoup


def team(rank, name, university, score, penalty, results):
    return {
        "Rank": int(rank),
        "TeamName": name,
        "University": university,
        "TotalResult": {"Score": int(score), "Penalty": int(penalty)},
        "TaskResults": results,
    }


def result(elapsed, score, penalty):
    return {"Elapsed": elapsed, "Score": score, "Penalty": penalty}


def text(cell):
    return cell.get_text(" ", strip=True)


def attempt_cell(value):
    attempts, time = value.removeprefix("★").strip().split("/")
    attempts = int(attempts)
    if time in {"-", "--"}:
        return result(0, 0, attempts) if attempts else None
    return result(int(time), 1, attempts - 1)


def optional_attempt_cell(value):
    return attempt_cell(value) if value else None


def problem_results(problems, cells, parse):
    results = {}
    for problem, cell in zip(problems, cells, strict=True):
        parsed = parse(cell)
        if parsed is not None:
            results[problem] = parsed
    return results


def parse_pc2(soup):
    if "Final Scoreboard" not in soup.get_text(" ", strip=True):
        raise ValueError("PC²の最終順位表ではありません")
    table = next(table for table in soup.find_all("table") if table.find(string="Solved"))
    problems = [text(cell) for cell in table.find_all("th")[4:-1]]
    rows = {}
    for row in table.find_all("tr"):
        cells = row.find_all("td", recursive=False)
        if not cells or not text(cells[0]).isdigit():
            continue
        rank, label, score, penalty = map(text, cells[:4])
        match = re.fullmatch(r"(\d+): (.+) \((.+)\)", label)
        if not match:
            raise ValueError(f"チーム名の形式が不明です: {label}")
        key, name, university = match.groups()
        results = problem_results(problems, cells[4:-1], lambda cell: attempt_cell(text(cell)))
        if key in rows:
            raise ValueError(f"チームIDが重複しています: {key}")
        rows[key] = team(rank, name, university, score, penalty, results)
    return problems, rows


def parse_moj(soup):
    table = soup.select_one("table.m-icpc")
    problems = [text(cell) for cell in table.select("th.prob")]
    rows = {}
    for row in table.select("tr[data-place]"):
        rank = row["data-place"]
        if not rank:
            continue
        cells = row.find_all("td", recursive=False)
        team_cell = cells[2]
        name = "".join(team_cell.find_all(string=True, recursive=False)).strip()
        name = name.removeprefix(f"[{row['data-univ']}] ")
        key = row["data-login"]
        results = problem_results(problems, map(text, cells[3:-2]), optional_attempt_cell)
        if key in rows:
            raise ValueError(f"チームIDが重複しています: {key}")
        rows[key] = team(rank, name, row["data-ufull"], text(cells[-2]), text(cells[-1]), results)
    return problems, rows


def kattis_cell(cell):
    value = text(cell)
    if not value:
        return None
    match = re.fullmatch(r"(\d+) (?:(\d+) min|-)", value)
    marker = cell.find("span", recursive=False)
    status = marker.get("class", []) if marker else []
    if match and match[2] is not None and ({"first", "solved"} & set(status)):
        return attempt_cell(f"{match[1]}/{match[2]}")
    if match and match[2] is None and "attempted" in status:
        return attempt_cell(f"{match[1]}/-")
    raise ValueError(f"Kattisの問題別結果が確定していません: {value}")


def parse_kattis(soup):
    if any(marker in text(soup) for marker in ("Unfinalized results!", "Scoreboard frozen")):
        raise ValueError("Kattis順位表が未確定または凍結中です")
    table = soup.select_one("table.standings-table")
    header = table.select_one("thead tr").find_all("th", recursive=False)
    # 保存済みの旧形式（国旗列なし）と、現行の地域旗列つきHTMLに対応する。
    columns = {cell.get("data-name"): index for index, cell in enumerate(header)}
    problem_start = columns.get("problem1", 5)
    score_index = columns.get("solved", 3)
    penalty_index = columns.get("penalty", 4)
    logo_index = columns.get("logos", 2)
    problems = [text(cell) for cell in header[problem_start:]]
    rows = {}
    for line, row in enumerate(table.select("tbody tr"), start=1):
        cells = row.find_all("td", recursive=False)
        rank, name = map(text, cells[:2])
        university = cells[logo_index].find("img")["alt"]
        score, penalty = text(cells[score_index]), text(cells[penalty_index])
        results = problem_results(problems, cells[problem_start:], kattis_cell)
        rows[str(line)] = team(rank, name, university, score, penalty, results)
    return problems, rows


def opentrains_cell(cell):
    value = text(cell)
    if value == ".":
        return None
    if re.fullmatch(r"-\d+", value):
        return result(0, 0, int(value[1:]))
    match = re.fullmatch(r"\+(\d*)\s+(\d+):([0-5]\d)", value)
    if not match:
        raise ValueError(f"問題別結果の形式が不明です: {value}")
    penalty, hours, minutes = match.groups()
    return result(60 * int(hours) + int(minutes), 1, int(penalty or 0))


def parse_opentrains(soup):
    table = soup.select_one("table.standings")
    problems = [text(cell) for cell in table.select("th.problem")]
    rows = {}
    for row in table.find_all("tr"):
        rank = row.find("td", class_="rankl")
        if rank is None:
            continue
        cells = row.find_all("td", recursive=False)
        label = text(cells[1])
        university, label = label.split(": ", 1)
        name, _ = label.rsplit(" (", 1)
        results = problem_results(problems, cells[2:-2], opentrains_cell)
        rows[str(len(rows) + 1)] = team(text(rank), name, university, text(cells[-2]), text(cells[-1]), results)
    return problems, rows


def parse_tsv(path):
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file, delimiter="\t")
        columns = ["Rank", "TeamName", "University", "Score", "Penalty"]
        if reader.fieldnames is None or reader.fieldnames[:5] != columns:
            raise ValueError("転記TSVの列名が不正です")
        problems = reader.fieldnames[5:]
        rows = {}
        for line, row in enumerate(reader, start=2):
            if None in row or None in row.values():
                raise ValueError(f"転記TSVの{line}行目の列数が不正です")
            results = problem_results(problems, (row[p] for p in problems), optional_attempt_cell)
            rows[str(line)] = team(
                row["Rank"], row["TeamName"], row["University"], row["Score"], row["Penalty"], results
            )
    return problems, rows


def verify(problems, teams, duration):
    if not problems or len(problems) != len(set(problems)) or not teams:
        raise ValueError("問題またはチームの一覧が不正です")
    for entry in teams:
        values = entry["TaskResults"].values()
        accepted = [cell for cell in values if cell["Score"] == 1]
        penalty = sum(cell["Elapsed"] + 20 * cell["Penalty"] for cell in accepted)
        total = entry["TotalResult"]
        if not entry["TeamName"] or not entry["University"]:
            raise ValueError(f"チーム名または大学名がありません: {entry}")
        if any(not 0 <= cell["Elapsed"] <= duration or cell["Penalty"] < 0 for cell in values):
            raise ValueError(f"正解時刻または誤答数が範囲外です: {entry['TeamName']}")
        if (len(accepted), penalty) != (total["Score"], total["Penalty"]):
            raise ValueError(
                f"{entry['TeamName']}: 問題別集計 {(len(accepted), penalty)} が最終順位表 {total} と一致しません"
            )


def unique_team_names(rows):
    # Replayはチーム名で系列を識別するため、同名のチームには所属を付ける。
    names = Counter(entry["TeamName"] for entry in rows.values())
    for entry in rows.values():
        if names[entry["TeamName"]] > 1:
            entry["TeamName"] += f" ({entry['University']})"
    names = Counter(entry["TeamName"] for entry in rows.values())
    for key, entry in rows.items():
        if names[entry["TeamName"]] > 1:
            entry["TeamName"] += f" [{key}]"
    if len({entry["TeamName"] for entry in rows.values()}) != len(rows):
        raise ValueError("チーム名の重複を解消できませんでした")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    formats = {"pc2": parse_pc2, "moj": parse_moj, "kattis": parse_kattis, "opentrains": parse_opentrains}
    parser.add_argument("format", choices=[*formats, "tsv"])
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--duration", type=int, default=300, help="順位推移に含める最終分")
    args = parser.parse_args()

    if args.format == "tsv":
        problems, rows = parse_tsv(args.input)
    else:
        soup = BeautifulSoup(args.input.read_text(encoding="utf-8"), "html.parser")
        problems, rows = formats[args.format](soup)
    teams = list(rows.values())
    verify(problems, teams, args.duration)
    unique_team_names(rows)
    data = {
        "ContestData": {"UnitTime": "minute", "Penalty": 20, "Duration": args.duration, "TaskInfo": problems},
        "StandingsData": teams,
    }
    args.output.write_text(json.dumps(data, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{args.output.name}: {len(teams)}チーム・{len(problems)}問")


if __name__ == "__main__":
    main()
