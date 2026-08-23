#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def percent(saved: float, baseline: float) -> float | None:
    return None if baseline <= 0 else round((saved / baseline) * 100.0, 2)


def calculate_gain(metrics: dict[str, Any]) -> dict[str, Any]:
    baseline = metrics.get("comparisonBaseline", {})
    actual = metrics.get("deliveryOutcome", {})
    if baseline.get("status") != "comparable":
        return {
            "calculationVersion": 1,
            "status": "not-computable",
            "reason": baseline.get("reason") or "No comparable baseline was approved.",
            "elapsedMinutesSaved": None,
            "elapsedGainPercent": None,
            "humanEffortMinutesSaved": None,
            "humanEffortGainPercent": None,
            "reworkMinutesSaved": None,
            "escapedDefectsReduction": None,
        }

    elapsed_saved = baseline["elapsedMinutes"] - actual["elapsedMinutes"]
    human_saved = baseline["humanEffortMinutes"] - actual["humanEffortMinutes"]
    rework_saved = baseline["reworkMinutes"] - actual["reworkMinutes"]
    return {
        "calculationVersion": 1,
        "status": "computed",
        "reason": None,
        "elapsedMinutesSaved": elapsed_saved,
        "elapsedGainPercent": percent(elapsed_saved, baseline["elapsedMinutes"]),
        "humanEffortMinutesSaved": human_saved,
        "humanEffortGainPercent": percent(human_saved, baseline["humanEffortMinutes"]),
        "reworkMinutesSaved": rework_saved,
        "escapedDefectsReduction": baseline["escapedDefects"] - metrics["escapedDefects"],
    }


def load_object(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object: {path}")
    return value


def find_metrics(root: Path) -> list[Path]:
    return [root] if root.is_file() else sorted(root.rglob("factory-metrics.json"))


def build_report(paths: list[Path], update: bool) -> dict[str, Any]:
    slices: list[dict[str, Any]] = []
    lesson_counts = {"reviewed-local": 0, "control-updated": 0, "revalidated": 0}
    for path in paths:
        metrics = load_object(path)
        gain = calculate_gain(metrics)
        if update:
            metrics["gain"] = gain
            path.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
        records_path = path.with_name("learning-records.json")
        records: list[dict[str, Any]] = []
        if records_path.is_file():
            document = load_object(records_path)
            records = [item for item in document.get("records", []) if isinstance(item, dict)]
            for item in records:
                status = item.get("status")
                if status in lesson_counts:
                    lesson_counts[status] += 1
        slices.append({
            "sliceId": metrics.get("sliceId"),
            "metricsPath": str(path),
            "baselineStatus": metrics.get("comparisonBaseline", {}).get("status"),
            "gain": gain,
            "lessonCount": len(records),
        })

    comparable = [item for item in slices if item["gain"]["status"] == "computed"]
    return {
        "schemaVersion": 1,
        "sliceCount": len(slices),
        "comparableSliceCount": len(comparable),
        "notComparableSliceCount": len(slices) - len(comparable),
        "totals": {
            "elapsedMinutesSaved": sum(item["gain"]["elapsedMinutesSaved"] for item in comparable),
            "humanEffortMinutesSaved": sum(item["gain"]["humanEffortMinutesSaved"] for item in comparable),
            "reworkMinutesSaved": sum(item["gain"]["reworkMinutesSaved"] for item in comparable),
            "escapedDefectsReduction": sum(item["gain"]["escapedDefectsReduction"] for item in comparable),
        },
        "lessons": lesson_counts,
        "slices": slices,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Calculate migration gain and aggregate learning records")
    parser.add_argument("root", type=Path, help="Migration root or one factory-metrics.json file")
    parser.add_argument("--update", action="store_true", help="Write calculated gain into metrics files")
    parser.add_argument("--output", type=Path, help="Optional JSON report path")
    args = parser.parse_args()
    paths = find_metrics(args.root.resolve())
    if not paths:
        parser.error("No factory-metrics.json files found")
    output = json.dumps(build_report(paths, args.update), indent=2) + "\n"
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
