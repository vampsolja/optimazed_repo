from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import gate_measurement


def record(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "run_id": "pair-1-baseline",
        "pair_id": "pair-1",
        "arm": "baseline",
        "task_id": "quote-check-path",
        "repetition": 1,
        "agent_ms": 1000,
        "review_ms": 200,
        "fix_ms": 100,
        "prompt_tokens": 500,
        "completion_tokens": 100,
        "tool_calls": 5,
        "retries": 0,
        "acceptance_failures": 0,
        "suite_regressions": 0,
        "review_defects": 0,
        "rework_cycles": 0,
        "outcome": "completed",
        "acceptance_check": "completed",
        "suite_check": "completed",
        "review": "completed",
    }
    base.update(overrides)
    return base


def write_jsonl(path: Path, records: list[dict[str, object]]) -> None:
    path.write_text("\n".join(json.dumps(item) for item in records) + "\n", encoding="utf-8")


def paired_records() -> list[dict[str, object]]:
    return [
        record(
            run_id="pair-1-baseline",
            pair_id="pair-1",
            arm="baseline",
            repetition=1,
            agent_ms=1000,
            review_ms=200,
            fix_ms=100,
            prompt_tokens=500,
            completion_tokens=100,
            tool_calls=5,
            retries=0,
            acceptance_failures=1,
            suite_regressions=0,
            review_defects=1,
            rework_cycles=1,
            reasoning_tokens=50,
        ),
        record(
            run_id="pair-2-baseline",
            pair_id="pair-2",
            arm="baseline",
            repetition=2,
            agent_ms=3000,
            review_ms=400,
            fix_ms=300,
            prompt_tokens=700,
            completion_tokens=300,
            tool_calls=7,
            retries=1,
            acceptance_failures=0,
            suite_regressions=1,
            review_defects=0,
            rework_cycles=0,
            reasoning_tokens=None,
        ),
        record(
            run_id="pair-1-gated",
            pair_id="pair-1",
            arm="gated",
            repetition=1,
            agent_ms=1500,
            review_ms=300,
            fix_ms=0,
            prompt_tokens=600,
            completion_tokens=200,
            tool_calls=8,
            retries=1,
            reasoning_tokens=60,
        ),
        record(
            run_id="pair-2-gated",
            pair_id="pair-2",
            arm="gated",
            repetition=2,
            agent_ms=2500,
            review_ms=500,
            fix_ms=100,
            prompt_tokens=800,
            completion_tokens=400,
            tool_calls=10,
            retries=2,
            reasoning_tokens=40,
        ),
    ]


class SummaryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.summary = gate_measurement.summarize(gate_measurement.parse_records(paired_records()))

    def test_pairs_and_arm_totals(self) -> None:
        self.assertEqual(self.summary["pairs"], 2)
        self.assertEqual(self.summary["records"], 4)
        baseline = self.summary["arms"]["baseline"]
        gated = self.summary["arms"]["gated"]
        self.assertEqual(baseline["n"], 2)
        self.assertEqual(gated["n"], 2)
        self.assertEqual(baseline["defect_free"], 0)
        self.assertEqual(baseline["defect_free_rate"], 0.0)
        self.assertEqual(gated["defect_free"], 2)
        self.assertEqual(gated["defect_free_rate"], 1.0)
        self.assertEqual(baseline["acceptance_failures"], 1)
        self.assertEqual(baseline["suite_regressions"], 1)
        self.assertEqual(baseline["review_defects"], 1)
        self.assertEqual(baseline["rework_cycles"], 1)
        self.assertEqual(gated["acceptance_failures"], 0)
        self.assertEqual(gated["suite_regressions"], 0)
        self.assertEqual(gated["review_defects"], 0)
        self.assertEqual(gated["rework_cycles"], 0)

    def test_time_medians_totals_and_ranges(self) -> None:
        baseline = self.summary["arms"]["baseline"]["time_ms"]
        self.assertEqual(baseline["agent"], {"total": 4000.0, "median": 2000.0, "min": 1000.0, "max": 3000.0})
        self.assertEqual(baseline["review"], {"total": 600.0, "median": 300.0, "min": 200.0, "max": 400.0})
        self.assertEqual(baseline["fix"], {"total": 400.0, "median": 200.0, "min": 100.0, "max": 300.0})
        self.assertEqual(baseline["total"], {"total": 5000.0, "median": 2500.0, "min": 1300.0, "max": 3700.0})
        gated = self.summary["arms"]["gated"]["time_ms"]
        self.assertEqual(gated["total"], {"total": 4900.0, "median": 2450.0, "min": 1800.0, "max": 3100.0})

    def test_resource_totals_and_optional_fields(self) -> None:
        baseline = self.summary["arms"]["baseline"]["resources"]
        gated = self.summary["arms"]["gated"]["resources"]
        self.assertEqual(baseline["prompt_tokens"], {"total": 1200, "median": 600.0, "min": 500, "max": 700})
        self.assertEqual(baseline["completion_tokens"], {"total": 400, "median": 200.0, "min": 100, "max": 300})
        self.assertEqual(baseline["total_tokens"], {"total": 1600, "median": 800.0, "min": 600, "max": 1000})
        self.assertEqual(baseline["tool_calls"], {"total": 12, "median": 6.0, "min": 5, "max": 7})
        self.assertEqual(baseline["retries"], {"total": 1, "median": 0.5, "min": 0, "max": 1})
        self.assertEqual(gated["total_tokens"], {"total": 2000, "median": 1000.0, "min": 800, "max": 1200})
        self.assertEqual(gated["tool_calls"], {"total": 18, "median": 9.0, "min": 8, "max": 10})
        self.assertIsNone(baseline["reasoning_tokens"])
        self.assertEqual(
            gated["reasoning_tokens"],
            {"total": 100, "median": 50.0, "min": 40, "max": 60},
        )
        self.assertIsNone(baseline["cache_read_tokens"])
        self.assertIsNone(gated["cache_write_tokens"])

    def test_missing_resource_fields_are_allowed_and_report_na(self) -> None:
        baseline = record(run_id="a", pair_id="a", arm="baseline", prompt_tokens=None)
        del baseline["completion_tokens"]
        del baseline["tool_calls"]
        baseline["retries"] = None
        records = [baseline, record(run_id="b", pair_id="a", arm="gated")]
        summary = gate_measurement.summarize(gate_measurement.parse_records(records))
        resources = summary["arms"]["baseline"]["resources"]
        for field in ("prompt_tokens", "completion_tokens", "total_tokens", "tool_calls", "retries"):
            self.assertIsNone(resources[field])
        self.assertIsNotNone(summary["arms"]["gated"]["resources"]["total_tokens"])
        text = gate_measurement.render(summary)
        self.assertIn("prompt_tokens=n/a", text)
        self.assertIn("total_tokens=n/a", text)
        self.assertIn("tool_calls=n/a", text)

    def test_comparison_applies_documented_decision_rule(self) -> None:
        comparison = self.summary["comparison"]
        self.assertEqual(comparison["defect_free_rate_delta"], 1.0)
        self.assertEqual(
            comparison["defect_measures_improved"],
            ["acceptance_failures", "suite_regressions", "review_defects", "rework_cycles"],
        )
        self.assertIsNone(comparison["gate_benefit"])

    def test_incomplete_or_legacy_records_never_yield_benefit(self) -> None:
        records = paired_records() + [
            record(run_id="c", pair_id="c", repetition=3),
            record(run_id="d", pair_id="c", repetition=3, arm="gated"),
        ]
        for field, value in (("outcome", "timeout"), ("acceptance_check", "not_run"),
                             ("suite_check", "unknown"), ("review", "not_run")):
            changed = [dict(item) for item in records]
            changed[-1][field] = value
            summary = gate_measurement.summarize(gate_measurement.parse_records(changed))
            self.assertIsNone(summary["comparison"]["gate_benefit"])
            self.assertIsNone(summary["comparison"]["defect_measures_improved"])
            self.assertEqual(summary["arms"]["gated"]["fully_evaluated"], 2)
            self.assertEqual(summary["arms"]["gated"]["defect_free"], 2)
            self.assertIsNone(summary["arms"]["gated"]["defect_free_rate"])
            self.assertIn("defect_free_rate_delta=n/a", gate_measurement.render(summary))
        legacy = [dict(item) for item in records]
        for field in ("outcome", "acceptance_check", "suite_check", "review"):
            legacy[-1].pop(field)
        summary = gate_measurement.summarize(gate_measurement.parse_records(legacy))
        self.assertIsNone(summary["comparison"]["gate_benefit"])
        self.assertEqual(summary["arms"]["gated"]["defect_free"], 2)

    def test_missing_counts_are_unknown_unless_check_completed(self) -> None:
        raw = record(acceptance_check="not_run", acceptance_failures=None)
        parsed = gate_measurement.parse_record(raw, "test")
        self.assertIsNone(parsed.acceptance_failures)
        other = record(run_id="pair-1-gated", arm="gated")
        summary = gate_measurement.summarize(gate_measurement.parse_records([raw, other]))
        self.assertIsNone(summary["arms"]["baseline"]["acceptance_failures"])
        self.assertIn("acceptance_failures=n/a", gate_measurement.render(summary))
        self.assertIsNone(summary["comparison"]["gate_benefit"])
        raw["acceptance_check"] = "completed"
        with self.assertRaisesRegex(ValueError, "acceptance_failures"):
            gate_measurement.parse_record(raw, "test")

    def test_invalid_evaluation_status_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "outcome"):
            gate_measurement.parse_record(record(outcome="approved"), "test")

    def test_summarize_rejects_unpaired_records(self) -> None:
        parsed = gate_measurement.parse_record(record(), "test")
        with self.assertRaisesRegex(ValueError, "missing gated"):
            gate_measurement.summarize([parsed])

    def test_three_pairs_apply_rule_only_for_a_single_task(self) -> None:
        records = paired_records() + [
            record(run_id="pair-3-baseline", pair_id="pair-3", repetition=3, acceptance_failures=1),
            record(run_id="pair-3-gated", pair_id="pair-3", repetition=3, arm="gated"),
        ]
        summary = gate_measurement.summarize(gate_measurement.parse_records(records))
        self.assertTrue(summary["comparison"]["gate_benefit"])
        self.assertIn("gate_benefit=yes", gate_measurement.render(summary))
        records[-2]["task_id"] = records[-1]["task_id"] = "another-task"
        summary = gate_measurement.summarize(gate_measurement.parse_records(records))
        self.assertIsNone(summary["comparison"]["gate_benefit"])

    def test_three_pairs_can_fail_decision_rule(self) -> None:
        records = []
        for repetition in range(1, 4):
            for arm in ("baseline", "gated"):
                records.append(record(run_id=f"{repetition}-{arm}", pair_id=str(repetition),
                                      repetition=repetition, arm=arm,
                                      review_defects=1 if arm == "gated" else 0))
        summary = gate_measurement.summarize(gate_measurement.parse_records(records))
        self.assertFalse(summary["comparison"]["gate_benefit"])
        self.assertIn("gate_benefit=no", gate_measurement.render(summary))

    def test_gate_benefit_compares_unrounded_defect_free_rates(self) -> None:
        baseline = {
            "n": 100000,
            "defect_free": 99990,
            "acceptance_failures": 1,
            "suite_regressions": 0,
            "review_defects": 0,
            "rework_cycles": 0,
        }
        gated = {
            "n": 100000,
            "defect_free": 99989,
            "acceptance_failures": 0,
            "suite_regressions": 0,
            "review_defects": 0,
            "rework_cycles": 0,
        }
        self.assertEqual(round(99989 / 100000, 4), round(99990 / 100000, 4))
        self.assertFalse(gate_measurement._gate_benefit(baseline, gated))

    def test_no_gate_benefit_when_defect_free_rate_drops(self) -> None:
        records = [
            record(run_id="a", pair_id="a", arm="baseline"),
            record(run_id="b", pair_id="a", arm="gated"),
            record(run_id="c", pair_id="b", arm="baseline", repetition=2),
            record(
                run_id="d",
                pair_id="b",
                arm="gated",
                repetition=2,
                review_defects=1,
            ),
        ]
        # Baseline pair b is defect-free; gated pair b has a review defect.
        summary = gate_measurement.summarize(gate_measurement.parse_records(records))
        self.assertIsNone(summary["comparison"]["gate_benefit"])
        self.assertEqual(summary["comparison"]["defect_measures_improved"], [])

    def test_single_pair_is_supported(self) -> None:
        records = [
            record(run_id="a", pair_id="a", arm="baseline"),
            record(run_id="b", pair_id="a", arm="gated"),
        ]
        summary = gate_measurement.summarize(gate_measurement.parse_records(records))
        self.assertEqual(summary["pairs"], 1)
        self.assertEqual(summary["arms"]["baseline"]["time_ms"]["total"]["median"], 1300.0)
        self.assertIsNone(summary["comparison"]["gate_benefit"])


class ValidationTests(unittest.TestCase):
    def test_extra_metadata_is_allowed(self) -> None:
        parsed = gate_measurement.parse_record(record(model="provider/model", notes="ok"), "test:1")
        self.assertEqual(parsed.run_id, "pair-1-baseline")

    def test_invalid_arm_and_ids_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            gate_measurement.parse_record(record(arm="control"), "test:1")
        for field in ("run_id", "pair_id", "task_id"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                gate_measurement.parse_record(record(**{field: " "}), "test:1")

    def test_invalid_numbers_are_rejected(self) -> None:
        for field, value in (
            ("agent_ms", -1),
            ("review_ms", True),
            ("fix_ms", float("nan")),
            ("fix_ms", float("inf")),
            ("prompt_tokens", -1),
            ("completion_tokens", True),
            ("repetition", 0),
            ("tool_calls", -1),
            ("retries", 1.5),
            ("acceptance_failures", -1),
            ("suite_regressions", True),
            ("review_defects", -1),
            ("rework_cycles", 0.5),
            ("reasoning_tokens", -1),
            ("cache_read_tokens", True),
            ("cache_write_tokens", "10"),
        ):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                gate_measurement.parse_record(record(**{field: value}), "test:1")

    def test_missing_required_fields_are_rejected(self) -> None:
        for field in sorted(gate_measurement.REQUIRED_FIELDS):
            raw = record()
            del raw[field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                gate_measurement.parse_record(raw, "test:1")

    def test_file_errors_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "runs.jsonl"
            path.write_text("\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "no records"):
                gate_measurement.load_records(path)
            path.write_text("{not json}\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "invalid JSON"):
                gate_measurement.load_records(path)
            path.write_text("[]\n", encoding="utf-8")
            with self.assertRaises(TypeError):
                gate_measurement.load_records(path)

    def test_duplicate_runs_and_arms_are_rejected(self) -> None:
        cases = [
            ([record(run_id="a"), record(run_id="a", arm="gated")], "duplicate run_id"),
            ([record(run_id="a"), record(run_id="b")], "duplicate arm"),
        ]
        for records, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                gate_measurement.parse_records(records)

    def test_pair_task_and_repetition_must_match(self) -> None:
        cases = [
            [
                record(run_id="a", pair_id="p", arm="baseline"),
                record(run_id="b", pair_id="p", arm="gated", task_id="other"),
            ],
            [
                record(run_id="a", pair_id="p", arm="baseline"),
                record(run_id="b", pair_id="p", arm="gated", repetition=2),
            ],
        ]
        for records in cases:
            with self.subTest(records=records), self.assertRaisesRegex(ValueError, "same task_id and repetition"):
                gate_measurement.parse_records(records)

    def test_unpaired_records_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "missing gated"):
            gate_measurement.parse_records([record(run_id="a", pair_id="a")])
        with self.assertRaisesRegex(ValueError, "missing baseline"):
            gate_measurement.parse_records([record(run_id="a", pair_id="a", arm="gated")])

    def test_duplicate_unit_across_pair_ids_is_rejected(self) -> None:
        records = [
            record(run_id="a", pair_id="a", arm="baseline", repetition=1),
            record(run_id="b", pair_id="a", arm="gated", repetition=1),
            record(run_id="c", pair_id="c", arm="baseline", repetition=1),
            record(run_id="d", pair_id="c", arm="gated", repetition=1),
        ]
        with self.assertRaisesRegex(ValueError, "duplicate unit"):
            gate_measurement.parse_records(records)


class CliTests(unittest.TestCase):
    def test_overflow_is_rejected_in_both_output_modes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "runs.jsonl"
            for field, value in (("agent_ms", 10**400), ("agent_ms", 1e308), ("prompt_tokens", 10**400)):
                records = paired_records()
                for item in records:
                    item[field] = value
                write_jsonl(path, records)
                for mode in ([], ["--json"]):
                    out, err = io.StringIO(), io.StringIO()
                    with redirect_stdout(out), redirect_stderr(err):
                        self.assertEqual(gate_measurement.main([str(path), *mode]), 2)
                    self.assertEqual(out.getvalue(), "")
                    self.assertIn("error:", err.getvalue())

    def test_large_finite_time_and_overflowing_run_total(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "runs.jsonl"
            records = [record(run_id="a", pair_id="a", arm="baseline", agent_ms=1e307),
                       record(run_id="b", pair_id="a", arm="gated", agent_ms=1e307)]
            write_jsonl(path, records)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(gate_measurement.main([str(path), "--json"]), 0)
            records[0].update(agent_ms=1e308, review_ms=1e308)
            write_jsonl(path, records)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(gate_measurement.main([str(path), "--json"]), 2)

    def test_json_and_text_modes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "runs.jsonl"
            write_jsonl(path, paired_records())
            text = io.StringIO()
            with redirect_stdout(text), redirect_stderr(io.StringIO()):
                self.assertEqual(gate_measurement.main([str(path)]), 0)
            self.assertIn("Pairs: 2", text.getvalue())
            self.assertIn("baseline", text.getvalue())
            self.assertIn("gated", text.getvalue())
            self.assertIn("No prices or currency are computed.", text.getvalue())
            payload = io.StringIO()
            with redirect_stdout(payload), redirect_stderr(io.StringIO()):
                self.assertEqual(gate_measurement.main([str(path), "--json"]), 0)
            summary = json.loads(payload.getvalue())
            self.assertEqual(summary["pairs"], 2)
            self.assertIsNone(summary["comparison"]["gate_benefit"])
            self.assertIn("not verified", summary["comparison"]["validity_note"])
            self.assertIn("gate_benefit=insufficient, mixed or incomplete data", text.getvalue())

    def test_render_includes_totals_and_ranges_for_all_metrics(self) -> None:
        summary = gate_measurement.summarize(gate_measurement.parse_records(paired_records()))
        text = gate_measurement.render(summary)
        self.assertIn("agent=median=2000.0 total=4000.0 range=1000.0..3000.0", text)
        self.assertIn("review=median=300.0 total=600.0 range=200.0..400.0", text)
        self.assertIn("fix=median=200.0 total=400.0 range=100.0..300.0", text)
        self.assertIn("tool_calls=median=6.0 total=12 range=5..7", text)
        self.assertIn("retries=median=0.5 total=1 range=0..1", text)
        self.assertIn("prompt_tokens=median=600.0 total=1200 range=500..700", text)

    def test_render_has_no_price_or_currency_markers(self) -> None:
        summary = gate_measurement.summarize(gate_measurement.parse_records(paired_records()))
        text = gate_measurement.render(summary)
        for marker in ("$", "€", "₽", "USD", "RUB"):
            self.assertNotIn(marker, text)
        for key in summary:
            self.assertNotIn("price", key)
            self.assertNotIn("cost", key)

    def test_invalid_input_and_missing_file_exit_two(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "runs.jsonl"
            write_jsonl(path, [record(run_id="a", pair_id="a")])
            stderr = io.StringIO()
            with redirect_stdout(io.StringIO()), redirect_stderr(stderr):
                self.assertEqual(gate_measurement.main([str(path)]), 2)
            self.assertIn("error:", stderr.getvalue())
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(gate_measurement.main([str(Path(directory) / "missing.jsonl")]), 2)


if __name__ == "__main__":
    unittest.main()
