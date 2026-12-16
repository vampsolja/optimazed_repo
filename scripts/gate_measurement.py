#!/usr/bin/env python3
"""Validate and aggregate paired baseline/gated SDLC gate measurements. No prices, no network."""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
import typing
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

ARMS = ("baseline", "gated")
REQUIRED_FIELDS = {
    "run_id",
    "pair_id",
    "arm",
    "task_id",
    "repetition",
    "agent_ms",
    "review_ms",
    "fix_ms",
    "prompt_tokens",
    "completion_tokens",
    "tool_calls",
    "retries",
    "acceptance_failures",
    "suite_regressions",
    "review_defects",
    "rework_cycles",
}
OPTIONAL_FIELDS = ("reasoning_tokens", "cache_read_tokens", "cache_write_tokens")
DEFECT_FIELDS = (
    "acceptance_failures",
    "suite_regressions",
    "review_defects",
    "rework_cycles",
)


@dataclass(frozen=True)
class RunRecord:
    run_id: str
    pair_id: str
    arm: str
    task_id: str
    repetition: int
    agent_ms: float
    review_ms: float
    fix_ms: float
    prompt_tokens: int
    completion_tokens: int
    tool_calls: int
    retries: int
    acceptance_failures: int
    suite_regressions: int
    review_defects: int
    rework_cycles: int
    reasoning_tokens: int | None = None
    cache_read_tokens: int | None = None
    cache_write_tokens: int | None = None

    @property
    def total_ms(self) -> float:
        return self.agent_ms + self.review_ms + self.fix_ms

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    @property
    def defect_free(self) -> bool:
        return (
            self.acceptance_failures == 0
            and self.suite_regressions == 0
            and self.review_defects == 0
        )


def _non_empty_str(value: object, field: str, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{where}: {field} must be a non-empty string")
    return value


def _positive_int(value: object, field: str, where: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{where}: {field} must be a positive integer")
    return value


def _non_negative_int(value: object, field: str, where: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{where}: {field} must be a non-negative integer")
    return value


def _non_negative_number(value: object, field: str, where: str) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value < 0
    ):
        raise ValueError(f"{where}: {field} must be a non-negative number")
    return float(value)


def parse_record(raw: object, where: str) -> RunRecord:
    if not isinstance(raw, dict):
        raise TypeError(f"{where}: record must be an object")
    missing = REQUIRED_FIELDS - set(raw)
    if missing:
        raise ValueError(f"{where}: missing fields: {', '.join(sorted(missing))}")
    arm = raw["arm"]
    if arm not in ARMS:
        raise ValueError(f"{where}: arm must be one of {list(ARMS)}")
    optional: dict[str, int | None] = {}
    for field in OPTIONAL_FIELDS:
        value = raw.get(field)
        optional[field] = (
            None if value is None else _non_negative_int(value, field, where)
        )
    return RunRecord(
        run_id=_non_empty_str(raw["run_id"], "run_id", where),
        pair_id=_non_empty_str(raw["pair_id"], "pair_id", where),
        arm=str(arm),
        task_id=_non_empty_str(raw["task_id"], "task_id", where),
        repetition=_positive_int(raw["repetition"], "repetition", where),
        agent_ms=_non_negative_number(raw["agent_ms"], "agent_ms", where),
        review_ms=_non_negative_number(raw["review_ms"], "review_ms", where),
        fix_ms=_non_negative_number(raw["fix_ms"], "fix_ms", where),
        prompt_tokens=_non_negative_int(raw["prompt_tokens"], "prompt_tokens", where),
        completion_tokens=_non_negative_int(
            raw["completion_tokens"], "completion_tokens", where
        ),
        tool_calls=_non_negative_int(raw["tool_calls"], "tool_calls", where),
        retries=_non_negative_int(raw["retries"], "retries", where),
        acceptance_failures=_non_negative_int(
            raw["acceptance_failures"], "acceptance_failures", where
        ),
        suite_regressions=_non_negative_int(
            raw["suite_regressions"], "suite_regressions", where
        ),
        review_defects=_non_negative_int(raw["review_defects"], "review_defects", where),
        rework_cycles=_non_negative_int(raw["rework_cycles"], "rework_cycles", where),
        reasoning_tokens=optional["reasoning_tokens"],
        cache_read_tokens=optional["cache_read_tokens"],
        cache_write_tokens=optional["cache_write_tokens"],
    )


def _validate_pairs(records: list[RunRecord]) -> None:
    seen_runs: set[str] = set()
    for record in records:
        if record.run_id in seen_runs:
            raise ValueError(f"duplicate run_id: {record.run_id}")
        seen_runs.add(record.run_id)

    by_pair: dict[str, dict[str, list[RunRecord]]] = {}
    for record in records:
        by_pair.setdefault(record.pair_id, {}).setdefault(record.arm, []).append(record)

    seen_units: set[tuple[str, int, str]] = set()
    for pair_id in sorted(by_pair):
        arms = by_pair[pair_id]
        for arm in ARMS:
            values = arms.get(arm, [])
            if not values:
                raise ValueError(f"pair {pair_id}: missing {arm}")
            if len(values) > 1:
                raise ValueError(f"pair {pair_id}: duplicate arm {arm}")
        baseline = arms["baseline"][0]
        gated = arms["gated"][0]
        if (baseline.task_id, baseline.repetition) != (gated.task_id, gated.repetition):
            raise ValueError(
                f"pair {pair_id}: baseline and gated must have the same task_id and repetition"
            )
        for record in (baseline, gated):
            unit = (record.task_id, record.repetition, record.arm)
            if unit in seen_units:
                raise ValueError(
                    f"duplicate unit: task {record.task_id}, repetition {record.repetition}, arm {record.arm}"
                )
            seen_units.add(unit)


def parse_records(raw_records: Iterable[object]) -> list[RunRecord]:
    raw_list = list(raw_records)
    if not raw_list:
        raise ValueError("no records found")
    records = [
        parse_record(raw, f"record {number}") for number, raw in enumerate(raw_list, start=1)
    ]
    _validate_pairs(records)
    return records


def load_records(path: Path) -> list[RunRecord]:
    records: list[RunRecord] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        where = f"{path.name}:{number}"
        try:
            raw = json.loads(line)
        except json.JSONDecodeError as error:
            raise ValueError(f"{where}: invalid JSON: {error.msg}") from error
        records.append(parse_record(raw, where))
    if not records:
        raise ValueError(f"{path}: no records found")
    _validate_pairs(records)
    return records


def _time_stats(values: Iterable[float]) -> dict[str, float]:
    items = [float(value) for value in values]
    return {
        "total": round(sum(items), 2),
        "median": round(float(statistics.median(items)), 2),
        "min": round(min(items), 2),
        "max": round(max(items), 2),
    }


def _resource_stats(values: Iterable[int]) -> dict[str, int | float]:
    items = [int(value) for value in values]
    return {
        "total": sum(items),
        "median": round(float(statistics.median(items)), 2),
        "min": min(items),
        "max": max(items),
    }


def _optional_resource_stats(
    records: list[RunRecord], field: str
) -> dict[str, int | float] | None:
    values = [getattr(record, field) for record in records]
    if any(value is None for value in values):
        return None
    return _resource_stats(int(value) for value in values if value is not None)


def _arm_summary(records: list[RunRecord]) -> dict[str, typing.Any]:
    n = len(records)
    defect_free = sum(1 for record in records if record.defect_free)
    summary: dict[str, typing.Any] = {
        "n": n,
        "defect_free": defect_free,
        "defect_free_rate": round(defect_free / n, 4),
        "time_ms": {
            "agent": _time_stats(record.agent_ms for record in records),
            "review": _time_stats(record.review_ms for record in records),
            "fix": _time_stats(record.fix_ms for record in records),
            "total": _time_stats(record.total_ms for record in records),
        },
        "resources": {
            "prompt_tokens": _resource_stats(record.prompt_tokens for record in records),
            "completion_tokens": _resource_stats(
                record.completion_tokens for record in records
            ),
            "total_tokens": _resource_stats(record.total_tokens for record in records),
            "tool_calls": _resource_stats(record.tool_calls for record in records),
            "retries": _resource_stats(record.retries for record in records),
        },
    }
    for field in DEFECT_FIELDS:
        summary[field] = sum(getattr(record, field) for record in records)
    for field in OPTIONAL_FIELDS:
        summary["resources"][field] = _optional_resource_stats(records, field)
    return summary


def _gate_benefit(
    baseline: dict[str, typing.Any], gated: dict[str, typing.Any]
) -> bool:
    no_lower_rate = (
        gated["defect_free"] * baseline["n"]
        >= baseline["defect_free"] * gated["n"]
    )
    improved = any(gated[field] < baseline[field] for field in DEFECT_FIELDS)
    return no_lower_rate and improved


def summarize(records: list[RunRecord]) -> dict[str, typing.Any]:
    if not records:
        raise ValueError("no records to summarize")
    arms = {
        arm: _arm_summary([record for record in records if record.arm == arm])
        for arm in ARMS
    }
    baseline = arms["baseline"]
    gated = arms["gated"]
    improved = [
        field for field in DEFECT_FIELDS if gated[field] < baseline[field]
    ]
    rate_delta = round(gated["defect_free_rate"] - baseline["defect_free_rate"], 4)
    return {
        "pairs": len({record.pair_id for record in records}),
        "records": len(records),
        "arms": arms,
        "comparison": {
            "defect_free_rate_delta": rate_delta,
            "defect_measures_improved": improved,
            "gate_benefit": _gate_benefit(baseline, gated),
        },
    }


def _stats_text(stats: dict[str, int | float]) -> str:
    return f"median={stats['median']} total={stats['total']} range={stats['min']}..{stats['max']}"


def _optional_text(stats: dict[str, int | float] | None) -> str:
    if stats is None:
        return "n/a"
    return _stats_text(stats)


def render(summary: dict[str, typing.Any]) -> str:
    lines = [
        f"Pairs: {summary['pairs']}  records: {summary['records']}",
    ]
    for arm in ARMS:
        data = summary["arms"][arm]
        time = data["time_ms"]
        resources = data["resources"]
        lines.extend(
            [
                (
                    f"{arm}: n={data['n']} defect-free={data['defect_free']}/{data['n']} "
                    f"({data['defect_free_rate']:.2f}) acceptance_failures={data['acceptance_failures']} "
                    f"suite_regressions={data['suite_regressions']} "
                    f"review_defects={data['review_defects']} rework_cycles={data['rework_cycles']}"
                ),
                (
                    f"  time_ms: agent={_stats_text(time['agent'])} "
                    f"review={_stats_text(time['review'])} fix={_stats_text(time['fix'])} "
                    f"total={_stats_text(time['total'])}"
                ),
                (
                    f"  resources: prompt_tokens={_stats_text(resources['prompt_tokens'])} "
                    f"completion_tokens={_stats_text(resources['completion_tokens'])} "
                    f"total_tokens={_stats_text(resources['total_tokens'])} "
                    f"tool_calls={_stats_text(resources['tool_calls'])} "
                    f"retries={_stats_text(resources['retries'])}"
                ),
                (
                    f"  optional: reasoning={_optional_text(resources['reasoning_tokens'])} "
                    f"cache_read={_optional_text(resources['cache_read_tokens'])} "
                    f"cache_write={_optional_text(resources['cache_write_tokens'])}"
                ),
            ]
        )
    comparison = summary["comparison"]
    improved = ", ".join(comparison["defect_measures_improved"]) or "none"
    lines.extend(
        [
            (
                f"Comparison: defect_free_rate_delta={comparison['defect_free_rate_delta']:.2f} "
                f"defect_measures_improved={improved} "
                f"gate_benefit={'yes' if comparison['gate_benefit'] else 'no'}"
            ),
            "No prices or currency are computed.",
        ]
    )
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate and aggregate paired baseline/gated SDLC gate measurements.",
    )
    parser.add_argument("runs", type=Path, help="JSONL file with paired attempt records")
    parser.add_argument("--json", action="store_true", help="print the summary as JSON")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        records = load_records(args.runs)
        summary = summarize(records)
    except (OSError, ValueError, TypeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(render(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
