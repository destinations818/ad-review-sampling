"""Estimate ad policy violation rates from stratified random audit samples."""

import argparse
import csv
import json
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from math import comb
from pathlib import Path


@dataclass(frozen=True)
class Stratum:
    name: str
    population: int
    reviewed: int
    confirmed: int


def read_strata(path):
    fields = ["stratum", "population", "reviewed", "confirmed"]
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        if reader.fieldnames != fields:
            raise ValueError("expected a CSV header of " + ",".join(fields))
        strata = []
        seen = set()
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"CSV line {reader.line_num}: row length differs from header")
            name = row["stratum"].strip()
            if not name or name in seen:
                raise ValueError(f"CSV line {reader.line_num}: empty or duplicate stratum")
            try:
                population, reviewed, confirmed = (int(row[key]) for key in fields[1:])
            except ValueError as error:
                raise ValueError(f"CSV line {reader.line_num}: counts must be integers") from error
            if population < 1 or not 0 <= confirmed <= reviewed <= population:
                raise ValueError(
                    f"CSV line {reader.line_num}: require 0 <= confirmed <= reviewed <= population "
                    "and population >= 1"
                )
            seen.add(name)
            strata.append(Stratum(name, population, reviewed, confirmed))
        if not strata:
            raise ValueError("include at least one stratum")
    return strata


def lower_bound(population, reviewed, observed, tail_alpha):
    """Smallest feasible count whose upper sampling tail exceeds tail_alpha."""
    if observed == 0:
        return 0
    denominator = comb(population, reviewed)
    low, high = observed, population - reviewed + observed
    while low < high:
        candidate = (low + high) // 2
        most = min(reviewed, candidate)
        numerator = sum(
            comb(candidate, positives) * comb(population - candidate, reviewed - positives)
            for positives in range(observed, most + 1)
        )
        if numerator * tail_alpha.denominator > denominator * tail_alpha.numerator:
            high = candidate
        else:
            low = candidate + 1
    return low


def count_interval(stratum, tail_alpha):
    population, reviewed, confirmed = stratum.population, stratum.reviewed, stratum.confirmed
    if reviewed == population:
        return confirmed, confirmed
    if reviewed == 0:
        return 0, population
    low = lower_bound(population, reviewed, confirmed, tail_alpha)
    high = population - lower_bound(population, reviewed, reviewed - confirmed, tail_alpha)
    return low, high


def summarize(strata, confidence):
    population = sum(s.population for s in strata)
    reviewed = sum(s.reviewed for s in strata)
    uncertain_samples = sum(0 < s.reviewed < s.population for s in strata)
    tail_alpha = (1 - confidence) / (2 * max(1, uncertain_samples))
    rows = []
    estimated = Fraction(0)
    lower_total = upper_total = 0
    for stratum in strata:
        low, high = count_interval(stratum, tail_alpha)
        lower_total += low
        upper_total += high
        rate = None
        if stratum.reviewed:
            rate = Fraction(stratum.confirmed, stratum.reviewed)
            estimated += rate * stratum.population
        rows.append({
            "stratum": stratum.name,
            "population": stratum.population,
            "reviewed": stratum.reviewed,
            "confirmed": stratum.confirmed,
            "sample_rate": float(rate) if rate is not None else None,
            "population_count_interval": [low, high],
        })
    return {
        "confidence": float(confidence),
        "population": population,
        "reviewed": reviewed,
        "unweighted_review_rate": sum(s.confirmed for s in strata) / reviewed if reviewed else None,
        "estimated_population_rate": float(estimated / population) if all(s.reviewed for s in strata) else None,
        "population_count_interval": [lower_total, upper_total],
        "population_rate_interval": [lower_total / population, upper_total / population],
        "strata": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", type=Path)
    parser.add_argument("--confidence", default="0.95", help="Confidence level as a decimal share")
    args = parser.parse_args()
    try:
        level = Decimal(args.confidence)
        if not level.is_finite() or not 0 < level < 1:
            raise ValueError("confidence must be between 0 and 1, exclusive")
        report = summarize(read_strata(args.csv_path), Fraction(level))
    except (InvalidOperation, ValueError, OSError, csv.Error) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
