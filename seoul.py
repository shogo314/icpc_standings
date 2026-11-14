import argparse
from pathlib import Path
from bs4 import BeautifulSoup
import json
import re
from string import ascii_uppercase


def main():
    parser = argparse.ArgumentParser(description="保存済みSeoul順位表HTMLをJSONに変換する")
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--input", type=Path, help="ブラウザで描画後に保存したHTML")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    IN = args.input or root / "html" / f"{args.year} ICPC Asia Seoul Regional.html"
    OUT = args.output or root / "json" / f"standings_{args.year}_seoul.json"
    soup = BeautifulSoup(IN.read_text(encoding="utf-8"), "html.parser")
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
