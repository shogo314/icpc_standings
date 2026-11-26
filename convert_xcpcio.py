"""XCPCIOの公開提出ログから公式チームの順位推移用JSONを作る。"""

import argparse
import json
from pathlib import Path

from convert_scoreboard import result, team, unique_team_names, verify

ACCEPTED = "ACCEPTED"
REJECTED = {
    "WRONG_ANSWER",
    "RUNTIME_ERROR",
    "TIME_LIMIT_EXCEEDED",
    "MEMORY_LIMIT_EXCEEDED",
    "OUTPUT_LIMIT_EXCEEDED",
    "IDLENESS_LIMIT_EXCEEDED",
    "NO_OUTPUT",
    "REJECTED",
    "JUDGEMENT_FAILED",
    "HACKED",
}
IGNORED = {
    "COMPILATION_ERROR",
    "PRESENTATION_ERROR",
    "CONFIGURATION_ERROR",
    "SYSTEM_ERROR",
    "CANCELED",
    "SKIPPED",
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def display_name(value):
    if isinstance(value, str):
        return value
    return value["texts"][value["fallback_lang"]]


def aggregate(runs, team_ids, problems, duration_ms):
    # XCPCIOは同一時刻・同一チームの場合に正解を先に処理する。
    ordered = sorted(runs, key=lambda run: (run["timestamp"], run["status"] != ACCEPTED, run["id"]))
    results = {team_id: {} for team_id in team_ids}
    for run in ordered:
        team_id = run["team_id"]
        if team_id not in results or run.get("is_ignore", False):
            continue
        status = run["status"]
        if status in IGNORED:
            continue
        timestamp = run["timestamp"]
        if not 0 <= timestamp <= duration_ms:
            raise ValueError(f"競技時間外の提出があります: {run['id']}")
        problem = problems[str(run["problem_id"])]
        current = results[team_id].get(problem, result(0, 0, 0))
        if current["Score"]:
            continue
        if status == ACCEPTED:
            results[team_id][problem] = result(timestamp // 60000, 1, current["Penalty"])
        elif status in REJECTED:
            results[team_id][problem] = result(0, 0, current["Penalty"] + 1)
        else:
            raise ValueError(f"最終判定として扱えない結果です: {status}")
    return results


def ranking_key(entry):
    total = entry["TotalResult"]
    last_solve = max(
        (task["Elapsed"] for task in entry["TaskResults"].values() if task["Score"]),
        default=0,
    )
    return -total["Score"], total["Penalty"], last_solve


def convert(source):
    config = read_json(source / "config.json")
    options = config.get("options", {})
    duration_ms = config["end_time"] - config["start_time"]
    duration, remainder = divmod(duration_ms, 60000)
    if options.get("submission_timestamp_unit") != "millisecond":
        raise ValueError("ミリ秒単位の提出ログを指定してください")
    if options.get("calculation_of_penalty") not in (None, "in_minutes") or config["penalty"] != 1200:
        raise ValueError("分単位・誤答20分の順位表を指定してください")
    if duration <= 0 or remainder:
        raise ValueError("競技時間が分単位になっていません")

    problems = {str(problem["id"]): problem["label"] for problem in config["problems"]}
    if len(problems) != len(config["problems"]):
        raise ValueError("問題IDが重複しています")
    organizations = {
        organization["id"]: display_name(organization["name"])
        for organization in read_json(source / "organizations.json")
    }
    team_list = read_json(source / "team.json")
    all_teams = {entry["id"]: entry for entry in team_list}
    if len(all_teams) != len(team_list):
        raise ValueError("チームIDが重複しています")
    teams = {key: entry for key, entry in all_teams.items() if "official" in entry["group"]}
    runs = read_json(source / "run.json")
    if len(runs) != len({run["id"] for run in runs}):
        raise ValueError("提出IDが重複しています")
    if any(run["team_id"] not in all_teams or str(run["problem_id"]) not in problems for run in runs):
        raise ValueError("提出ログに未登録のチームまたは問題があります")
    results = aggregate(runs, teams, problems, duration_ms)

    rows = {}
    for team_id, entry in teams.items():
        task_results = results[team_id]
        accepted = [task for task in task_results.values() if task["Score"]]
        penalty = sum(task["Elapsed"] + 20 * task["Penalty"] for task in accepted)
        rows[team_id] = team(
            0, display_name(entry["name"]), organizations[entry["organization_id"]],
            len(accepted), penalty, task_results,
        )

    standings = sorted(rows.values(), key=ranking_key)
    rank = 0
    previous = None
    for place, entry in enumerate(standings, start=1):
        score = ranking_key(entry)
        if score != previous:
            rank = place
        entry["Rank"] = rank
        previous = score

    labels = list(problems.values())
    verify(labels, standings, duration)
    unique_team_names(rows)
    return {
        "ContestData": {"UnitTime": "minute", "Penalty": 20, "Duration": duration, "TaskInfo": labels},
        "StandingsData": standings,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = convert(args.source)
    args.output.write_text(json.dumps(data, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{args.output.name}: {len(data['StandingsData'])}チーム")


if __name__ == "__main__":
    main()
