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
    "acceptance_failures",
    "suite_regressions",
    "review_defects",
    "rework_cycles",
}
OPTIONAL_FIELDS = (
    "prompt_tokens",
    "completion_tokens",
    "tool_calls",
    "retries",
    "reasoning_tokens",
    "cache_read_tokens",
    "cache_write_tokens",
)
RESOURCE_FIELDS = (
    "prompt_tokens",
    "completion_tokens",
    "total_tokens",
    "tool_calls",
    "retries",
    "reasoning_tokens",
    "cache_read_tokens",
    "cache_write_tokens",
)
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
    acceptance_failures: int | None
    suite_regressions: int | None
    review_defects: int | None
    rework_cycles: int
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    tool_calls: int | None = None
    retries: int | None = None
    reasoning_tokens: int | None = None
    cache_read_tokens: int | None = None
    cache_write_tokens: int | None = None
    outcome: str = "unknown"
    acceptance_check: str = "unknown"
    suite_check: str = "unknown"
    review: str = "unknown"

    @property
    def fully_evaluated(self) -> bool:
        return self.outcome == "completed" and all(
            status == "completed" for status in (self.acceptance_check, self.suite_check, self.review)
        )

    @property
    def total_ms(self) -> float:
        return self.agent_ms + self.review_ms + self.fix_ms

    @property
    def total_tokens(self) -> int | None:
        if self.prompt_tokens is None or self.completion_tokens is None:
            return None
        return self.prompt_tokens + self.completion_tokens

    @property
    def defect_free(self) -> bool:
        return (
            self.fully_evaluated
            and self.acceptance_failures == 0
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


def _status(raw: dict, field: str, allowed: tuple[str, ...], where: str) -> str:
    value = raw.get(field, "unknown")
    if not isinstance(value, str) or value not in allowed:
        raise ValueError(f"{where}: {field} must be one of {list(allowed)}")
    return value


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
    statuses = {
        "acceptance_check": _status(raw, "acceptance_check", ("completed", "not_run", "unknown"), where),
        "suite_check": _status(raw, "suite_check", ("completed", "not_run", "unknown"), where),
        "review": _status(raw, "review", ("completed", "not_run", "unknown"), where),
    }
    counts = {}
    for field, status_field in (("acceptance_failures", "acceptance_check"),
                                ("suite_regressions", "suite_check"),
                                ("review_defects", "review")):
        value = raw[field]
        if value is None:
            if statuses[status_field] == "completed":
                raise ValueError(f"{where}: {field} is required when {status_field} is completed")
            counts[field] = None
        else:
            counts[field] = _non_negative_int(value, field, where)
    return RunRecord(
        run_id=_non_empty_str(raw["run_id"], "run_id", where),
        pair_id=_non_empty_str(raw["pair_id"], "pair_id", where),
        arm=str(arm),
        task_id=_non_empty_str(raw["task_id"], "task_id", where),
        repetition=_positive_int(raw["repetition"], "repetition", where),
        agent_ms=_non_negative_number(raw["agent_ms"], "agent_ms", where),
        review_ms=_non_negative_number(raw["review_ms"], "review_ms", where),
        fix_ms=_non_negative_number(raw["fix_ms"], "fix_ms", where),
        acceptance_failures=counts["acceptance_failures"],
        suite_regressions=counts["suite_regressions"],
        review_defects=counts["review_defects"],
        rework_cycles=_non_negative_int(raw["rework_cycles"], "rework_cycles", where),
        outcome=_status(raw, "outcome", ("completed", "timeout", "refused", "incomplete", "unknown"), where),
        acceptance_check=statuses["acceptance_check"],
        suite_check=statuses["suite_check"],
        review=statuses["review"],
        prompt_tokens=optional["prompt_tokens"],
        completion_tokens=optional["completion_tokens"],
        tool_calls=optional["tool_calls"],
        retries=optional["retries"],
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
    stats = {
        "total": round(sum(items), 2),
        "median": round(float(statistics.median(items)), 2),
        "min": round(min(items), 2),
        "max": round(max(items), 2),
    }
    if not all(math.isfinite(value) for value in stats.values()):
        raise ValueError("time aggregate exceeds supported numeric range")
    return stats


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
        "fully_evaluated": sum(1 for record in records if record.fully_evaluated),
        "defect_free_rate": round(defect_free / n, 4) if all(record.fully_evaluated for record in records) else None,
        "time_ms": {
            "agent": _time_stats(record.agent_ms for record in records),
            "review": _time_stats(record.review_ms for record in records),
            "fix": _time_stats(record.fix_ms for record in records),
            "total": _time_stats(record.total_ms for record in records),
        },
        "resources": {
            field: _optional_resource_stats(records, field)
            for field in RESOURCE_FIELDS
        },
    }
    for field in DEFECT_FIELDS:
        values = [getattr(record, field) for record in records]
        summary[field] = sum(value for value in values if value is not None) if all(value is not None for value in values) else None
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
    _validate_pairs(records)
    arms = {
        arm: _arm_summary([record for record in records if record.arm == arm])
        for arm in ARMS
    }
    baseline = arms["baseline"]
    gated = arms["gated"]
    all_evaluated = all(record.fully_evaluated for record in records)
    improved = (
        [field for field in DEFECT_FIELDS if gated[field] < baseline[field]]
        if all_evaluated else None
    )
    rate_delta = (
        round(gated["defect_free_rate"] - baseline["defect_free_rate"], 4)
        if gated["defect_free_rate"] is not None and baseline["defect_free_rate"] is not None
        else None
    )
    task_ids = {record.task_id for record in records}
    eligible = len(task_ids) == 1 and len(records) >= 6 and all(
        record.fully_evaluated for record in records
    )
    return {
        "pairs": len({record.pair_id for record in records}),
        "records": len(records),
        "arms": arms,
        "comparison": {
            "defect_free_rate_delta": rate_delta,
            "defect_measures_improved": improved,
            "gate_benefit": _gate_benefit(baseline, gated) if eligible else None,
            "validity_note": "Numerical rule only; experiment validity and completion are not verified.",
        },
    }


def _stats_text(stats: dict[str, int | float]) -> str:
    return f"median={stats['median']} total={stats['total']} range={stats['min']}..{stats['max']}"


def _count_text(value: int | None) -> str:
    return "n/a" if value is None else str(value)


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
        rate_text = f"{data['defect_free_rate']:.2f}" if data["defect_free_rate"] is not None else "n/a"
        lines.extend(
            [
                (
                    f"{arm}: n={data['n']} fully-evaluated={data['fully_evaluated']}/{data['n']} known-defect-free={data['defect_free']} "
                    f"({rate_text}) acceptance_failures={_count_text(data['acceptance_failures'])} "
                    f"suite_regressions={_count_text(data['suite_regressions'])} "
                    f"review_defects={_count_text(data['review_defects'])} rework_cycles={data['rework_cycles']}"
                ),
                (
                    f"  time_ms: agent={_stats_text(time['agent'])} "
                    f"review={_stats_text(time['review'])} fix={_stats_text(time['fix'])} "
                    f"total={_stats_text(time['total'])}"
                ),
                (
                    f"  resources: prompt_tokens={_optional_text(resources['prompt_tokens'])} "
                    f"completion_tokens={_optional_text(resources['completion_tokens'])} "
                    f"total_tokens={_optional_text(resources['total_tokens'])} "
                    f"tool_calls={_optional_text(resources['tool_calls'])} "
                    f"retries={_optional_text(resources['retries'])}"
                ),
                (
                    f"  optional: reasoning={_optional_text(resources['reasoning_tokens'])} "
                    f"cache_read={_optional_text(resources['cache_read_tokens'])} "
                    f"cache_write={_optional_text(resources['cache_write_tokens'])}"
                ),
            ]
        )
    comparison = summary["comparison"]
    improvements = comparison["defect_measures_improved"]
    improved = (", ".join(improvements) or "none") if improvements is not None else "n/a"
    delta = comparison["defect_free_rate_delta"]
    delta_text = f"{delta:.2f}" if delta is not None else "n/a"
    benefit = comparison["gate_benefit"]
    benefit_text = "insufficient, mixed or incomplete data" if benefit is None else ("yes" if benefit else "no")
    lines.extend(
        [
            (
                f"Comparison: defect_free_rate_delta={delta_text} "
                f"defect_measures_improved={improved} "
                f"gate_benefit={benefit_text}"
            ),
            "Gate benefit is a numerical rule, not verification of experiment validity.",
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
    except (OSError, ValueError, TypeError, OverflowError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(render(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
