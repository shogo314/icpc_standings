import argparse
from pathlib import Path
from bs4 import BeautifulSoup
import json
import re
from string import ascii_uppercase


def parse_published(published):
    assert published["schemaVersion"] == 1
    tasks = [p["id"] for p in sorted(published["problems"], key=lambda p: p["order"])]
    assert tasks and len(tasks) == len(set(tasks))
    contest = {"UnitTime": "minute", "Penalty": 20, "Duration": 300, "TaskInfo": tasks}
    rows = []
    for row in published["snapshot"]["standings"]:
        results = {}
        assert len(row["cells"]) == len(tasks)
        assert {cell["problemId"] for cell in row["cells"]} == set(tasks)
        for cell in row["cells"]:
            verdict = cell["verdict"]
            assert verdict in (None, "accepted", "failed"), verdict
            if verdict is None:
                assert cell["attempts"] == 0
                continue
            accepted = verdict == "accepted"
            elapsed = cell["solvedMinute"] if accepted else 0
            assert 0 <= elapsed <= contest["Duration"]
            failed = cell["failedAttempts"]
            assert failed >= 0
            results[cell["problemId"]] = {
                "Elapsed": elapsed, "Score": int(accepted), "Penalty": failed,
            }
        assert sum(r["Score"] for r in results.values()) == row["solved"]
        assert sum(r["Elapsed"] + 20 * r["Penalty"] for r in results.values() if r["Score"]) == row["penalty"]
        rows.append({
            "Rank": row["icpcRank"],
            "TotalResult": {"Score": row["solved"], "Penalty": row["penalty"]},
            "TeamName": row["team"]["name"],
            "University": row["team"]["group"],
            "TaskResults": results,
        })
    assert rows
    return contest, rows


def parse_legacy(soup, parser):
    standings = soup.select_one("#team-list")
    teams = standings.find_all("div", id=re.compile(r"^team-")) if standings else []
    if not teams:
        parser.error("チーム行がありません。順位表をブラウザで描画してからHTMLを保存してください。")
    problem_count = len(teams[0].select(".results .problem-result"))
    if not 1 <= problem_count <= len(ascii_uppercase):
        parser.error("HTMLから問題数を取得できません。")
    TaskInfo = list(ascii_uppercase[:problem_count])
    ContestData = {
        "UnitTime": "minute",
        "Penalty": 20,
        "Duration": 300,
        "TaskInfo": TaskInfo,
    }
    StandingsData = []
    for team in teams:
        data = {}
        Score = int(team.find("span", class_="solved-count").get_text(strip=True))
        Rank = int(team.find("span", class_="team-rank").get_text(strip=True))
        Penalty = int(team.find("span", class_="team-penalty").get_text(strip=True))
        TeamName = team.find("span", class_="team-name").get_text(strip=True)
        University = team.find("span", class_="team-represents").get_text(strip=True)
        data["Rank"] = Rank
        data["TotalResult"] = {
            "Score": Score,
            "Penalty": Penalty,
        }
        data["TeamName"] = TeamName
        data["University"] = University
        TaskResults = {}
        Score_ = 0
        Penalty_ = 0
        for n, problem in zip(
            TaskInfo,
            team.find("div", class_="results").find_all(
                "span", class_="problem-result"
            ),
            strict=True,
        ):
            if "solved" in problem["class"]:
                wa = int("0" + problem.get_text(strip=True)[1:])
                m = re.fullmatch(r"Solved at (\d+) min\.", problem["data-balloon"])
                assert m
                tm = int(m.group(1))
                TaskResults[n] = {
                    "Elapsed": tm,
                    "Score": 1,
                    "Penalty": wa,
                }
                assert 0 <= tm <= ContestData["Duration"]
                Score_ += 1
                Penalty_ += tm + wa * ContestData["Penalty"]
            elif "failed" in problem["class"]:
                wa = int(problem.get_text(strip=True)[1:])
                TaskResults[n] = {
                    "Elapsed": 0,
                    "Score": 0,
                    "Penalty": wa,
                }
            else:
                pass
        assert Penalty == Penalty_
        assert Score == Score_
        data["TaskResults"] = TaskResults
        StandingsData.append(data)
    return ContestData, StandingsData


def main():
    parser = argparse.ArgumentParser(description="保存済みSeoul順位表HTMLをJSONに変換する")
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--input", type=Path, help="公式公開HTML、またはブラウザで描画後に保存したHTML")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    season = f"{args.year}-{args.year + 1}"
    IN = args.input or root / "sources" / season / "asia-pacific" / f"{args.year}_seoul" / "scoreboard.html"
    OUT = args.output or root / "json" / f"standings_{args.year}_seoul.json"
    soup = BeautifulSoup(IN.read_text(encoding="utf-8"), "html.parser")
    embedded = soup.select_one("#publish-data")
    if embedded:
        ContestData, StandingsData = parse_published(json.loads(embedded.string))
    else:
        ContestData, StandingsData = parse_legacy(soup, parser)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as f:
        print(
            json.dumps(
                {
                    "ContestData": ContestData,
                    "StandingsData": StandingsData,
                },
                indent=4,
                ensure_ascii=False,
            ),
            file=f,
        )


if __name__ == "__main__":
    main()
