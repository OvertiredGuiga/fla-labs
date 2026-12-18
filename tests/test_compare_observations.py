"""Reconciliation tests with made-up local observations only."""
import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from compare_observations import OPTIONAL, REQUIRED, compare_observations  # noqa: E402


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "fixture.csv"
        self.other = Path(temp.name) / "other.csv"

    def record(self, source="one", **overrides):
        result = dict(
            match_id="m1", player_id="p1", metric="passes", scope="full_match", unit="count",
            value="12", source_id=source, source_url=f"https://{source}.example/m1",
            observed_at="2025-06-20T18:00:00-03:00", definition_id="passes-in-play-v1",
        )
        result.update(overrides)
        return result

    def write(self, path, *rows, definition=True):
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=REQUIRED + (OPTIONAL if definition else ()),
                                    extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)

    def result(self, *rows):
        self.write(self.path, *rows)
        return list(compare_observations([self.path]))[0]

    def test_decimal_equality_and_original_provenance(self):
        first = self.record(value="12.000")
        second = self.record("two", value="12")
        self.write(self.path, first)
        self.write(self.other, second)
        result, = compare_observations([self.path, self.other])
        self.assertEqual(result["status"], "agreement")
        group, = result["groups"]
        self.assertEqual(group["latest"], [first, second])
        self.assertEqual(group["sources_with_value"], 2)

    def test_unknown_is_not_zero_and_distinct_counts_are_conflicts(self):
        report = self.result(self.record(value="0"), self.record("two", value=""))
        self.assertEqual(report["status"], "insufficient")
        self.assertEqual(report["groups"][0]["sources_with_value"], 1)
        report = self.result(self.record(value="0"), self.record("two", value="0.01"))
        self.assertEqual(report["status"], "conflict")
        self.assertNotIn("average", report)

    def test_count_percentage_scope_and_definition(self):
        cases = [
            (dict(unit="%"), "incomparable", "different_scopes_or_units"),
            (dict(scope="first_half"), "incomparable", "different_scopes_or_units"),
            (dict(definition_id="another"), "incomparable", "different_metric_definitions"),
            (dict(definition_id=""), "needs_definition", "definition_id_missing_for_observed_value"),
        ]
        for overrides, status, reason in cases:
            with self.subTest(overrides=overrides):
                report = self.result(self.record(), self.record("two", **overrides))
                self.assertEqual((report["status"], report["reason"]), (status, reason))
        self.write(self.path, self.record(), self.record("two"), definition=False)
        report, = compare_observations([self.path])
        self.assertEqual(report["status"], "needs_definition")

    def test_same_source_revisions_never_add_votes(self):
        old = self.record(value="9", observed_at="2025-06-20T20:50:00Z")
        current = self.record(value="12")  # later, 21:00Z
        report = self.result(current, old, current)
        self.assertEqual(report["status"], "insufficient")
        group, = report["groups"]
        self.assertEqual(group["latest"], [current])
        self.assertEqual(group["revisions"], [old, current, current])
        self.assertEqual(self.result(current, old, self.record("two"))["status"], "agreement")

    def test_ambiguous_current_revision_is_not_arbitrarily_chosen(self):
        report = self.result(self.record(value="9"), self.record(), self.record("two"))
        group, = report["groups"]
        self.assertEqual(report["status"], "incomparable")
        self.assertEqual(group["ambiguous_source_ids"], ["one"])

    def test_invalid_timestamp_and_nonfinite_value_are_rejected(self):
        for values, error in [(dict(observed_at="2025-06-20"), "timezone"), (dict(value="NaN"), "decimal")]:
            with self.subTest(values=values):
                with self.assertRaisesRegex(ValueError, error):
                    self.result(self.record(**values))


if __name__ == "__main__":
    unittest.main()
