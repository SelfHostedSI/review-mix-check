import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import review_mix_check as R


class TestReviewMixCheck(unittest.TestCase):
    def test_simpson_paradox_mostly_mix_noise(self):
        # Every individual group improves, yet overall average falls due to cohort mix shift
        rows = (
            [{"period": "before", "rating": 4.5, "group": "casual"}] * 8
            + [{"period": "before", "rating": 2.0, "group": "power"}] * 2
            + [{"period": "after", "rating": 5.0, "group": "casual"}] * 2
            + [{"period": "after", "rating": 2.4, "group": "power"}] * 8
        )
        res = R.decompose_mix(rows)
        self.assertLess(res["observed_delta"], -0.5)
        self.assertGreater(res["within_group_delta"], 0.0)
        self.assertLess(res["mix_shift_delta"], -1.0)
        self.assertLess(res["identity_error"], 1e-7)
        self.assertEqual(res["verdict"], "mostly_mix_noise")

    def test_real_regression_detected(self):
        rows = (
            [{"period": "before", "rating": 5, "group": "ios"}] * 5
            + [{"period": "before", "rating": 4, "group": "android"}] * 5
            + [{"period": "after", "rating": 2, "group": "ios"}] * 5
            + [{"period": "after", "rating": 2, "group": "android"}] * 5
        )
        res = R.decompose_mix(rows)
        self.assertEqual(res["verdict"], "real_regression")
        self.assertAlmostEqual(res["mix_shift_delta"], 0.0, places=4)
        self.assertLess(res["identity_error"], 1e-7)

    def test_positive_within_effect_never_flagged_as_real_regression(self):
        # Within-group improvement (+0.6) masked by negative mix shift (-0.7) -> net -0.1
        rows = (
            [{"period": "before", "rating": 4.4, "group": "casual"}] * 7
            + [{"period": "before", "rating": 2.0, "group": "power"}] * 3
            + [{"period": "after", "rating": 5.0, "group": "casual"}] * 4
            + [{"period": "after", "rating": 2.6, "group": "power"}] * 6
        )
        res = R.decompose_mix(rows)
        self.assertLess(res["observed_delta"], 0.0)
        self.assertGreater(res["within_group_delta"], 0.0)
        self.assertEqual(res["verdict"], "mostly_mix_noise")

    def test_missing_period_raises(self):
        with self.assertRaises(ValueError):
            R.decompose_mix([{"period": "before", "rating": 5, "group": "a"}])
        with self.assertRaises(ValueError):
            R.decompose_mix([{"period": "before", "rating": 6, "group": "a"}, {"period": "after", "rating": 4, "group": "a"}])

    def test_cli_on_example_csv(self):
        sample = Path(__file__).resolve().parent.parent / "examples" / "simpson_paradox_reviews.csv"
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = R.main(["--csv", str(sample)])
        self.assertEqual(rc, 0)
        out = json.loads(buf.getvalue())
        self.assertEqual(out["verdict"], "mostly_mix_noise")
        self.assertLess(out["identity_error"], 1e-7)


if __name__ == "__main__":
    unittest.main()
