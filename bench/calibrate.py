"""Offline screening of task-matched instruction styles. No automatic deployment."""
import json
import sys
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/forkwing/scripts"))
from core.handoff import STYLES
from core.contracts import require


def calibrate(data):
    scope = {k: data[k] for k in ("host", "provider", "model", "role", "task_class")}
    require(all(isinstance(x, str) and x.strip() for x in scope.values()), "invalid scope")
    require(data["schema_version"] == 1, "invalid version")
    margin = data["min_gain"]
    require(type(margin) in (float, int) and 0 < margin <= 1, "invalid minimum gain")
    groups = {"train": {}, "holdout": {}}
    for record in data["tasks"]:
        name, split = record["id"], record["split"]
        require(isinstance(name, str) and name and split in groups and
                all(name not in group for group in groups.values()), "invalid or overlapping tasks")
        observations = record["outcomes"]
        require(set(observations) == set(STYLES), "unpaired styles")
        n = data["repetitions"]
        require(type(n) is int and n > 0, "missing repetition count")
        for outcomes in observations.values():
            require(isinstance(outcomes, list) and len(outcomes) == n and
                    all(type(x) is bool for x in outcomes), "invalid outcomes")
        groups[split][name] = {style: mean(values) for style, values in observations.items()}
    require(all(groups.values()), "need train and holdout tasks")

    def score(split, style):
        return mean(row[style] for row in groups[split].values())

    # Prefer the default in a tie. Never reselect on the held-out split.
    candidate = max(STYLES, key=lambda s: (score("train", s), s == "concise"))
    gains = {split: score(split, candidate) - score(split, "concise") for split in groups}
    # Keep the training winner fixed. Measure sensitivity to one holdout task.
    deltas = [row[candidate] - row["concise"] for row in groups["holdout"].values()]
    n = len(deltas)
    sensitivity = None
    if n > 1:
        total = sum(deltas)
        sensitivity = [(total - max(deltas)) / (n - 1), (total - min(deltas)) / (n - 1)]
    supported = min(gains.values()) >= margin and (sensitivity is None or sensitivity[0] >= margin)
    authentic = (data.get("synthetic") is False and data.get("matched_conditions") is True
                 and data.get("observed_identity") is True)
    return dict(schema_version=1, candidate=candidate, gains=gains, baseline="concise",
                holdout_leave_one_out=sensitivity,
                task_counts={s: len(rows) for s, rows in groups.items()},
                recommendation=dict(scope, held_out=True, style=candidate)
                if supported and authentic else None)


if __name__ == "__main__":
    try:
        print(json.dumps(calibrate(json.load(sys.stdin)), sort_keys=True))
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        sys.exit(f"Invalid calibration data: {error}")
