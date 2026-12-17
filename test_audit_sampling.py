from fractions import Fraction
from math import comb
from pathlib import Path
import unittest

from audit_sampling import Stratum, count_interval, read_strata, summarize


class SamplingTests(unittest.TestCase):
    def test_exact_coverage_on_small_finite_populations(self):
        tail = Fraction(1, 40)
        for population in range(2, 13):
            for reviewed in range(1, population):
                intervals = [
                    count_interval(Stratum("sample", population, reviewed, observed), tail)
                    for observed in range(reviewed + 1)
                ]
                for true_count in range(population + 1):
                    least = max(0, reviewed - (population - true_count))
                    most = min(true_count, reviewed)
                    covered = sum(
                        comb(true_count, i) * comb(population - true_count, reviewed - i)
                        for i in range(least, most + 1)
                        if intervals[i][0] <= true_count <= intervals[i][1]
                    )
                    self.assertGreaterEqual(Fraction(covered, comb(population, reviewed)), Fraction(19, 20))

    def test_zero_findings_still_have_positive_upper_bound(self):
        low, high = count_interval(Stratum("sample", 1000, 100, 0), Fraction(1, 40))
        self.assertEqual(low, 0)
        self.assertGreater(high, 0)

    def test_census_and_missing_stratum(self):
        report = summarize([Stratum("checked", 5, 5, 2), Stratum("unreviewed", 25, 0, 0)], Fraction(19, 20))
        self.assertEqual(report["population_count_interval"], [2, 27])
        self.assertIsNone(report["estimated_population_rate"])

    def test_sample_weights_in_synthetic_example(self):
        path = Path(__file__).resolve().parent / "examples" / "synthetic.csv"
        report = summarize(read_strata(path), Fraction(19, 20))
        self.assertEqual(report["estimated_population_rate"], 0.017)
        self.assertEqual(report["unweighted_review_rate"], 0.045)


if __name__ == "__main__":
    unittest.main()
