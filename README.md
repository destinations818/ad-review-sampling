# Ad Review Sampling

Estimate the prevalence of a policy violation among ads that passed moderation. Use a random audit of those ads, with separate samples for groups such as near-cutoff and lower-scored ads. The report weights each group by its size in the eligible inventory and gives a confidence interval for the total rate.

## Quick start

Use Python 3.9 or later.

```sh
python3 audit_sampling.py examples/synthetic.csv --confidence 0.95
python3 -m unittest -v
```

The included example is synthetic. It reviews 100 ads from each of two strata.

| Stratum | Ads that passed | Reviewed | Confirmed violations | Sample rate |
|---|---:|---:|---:|---:|
| Near cutoff | 1,000 | 100 | 8 | 8.0% |
| Below cutoff | 9,000 | 100 | 1 | 1.0% |

The unweighted review rate is **4.5%**. Weighting by the 10% and 90% shares of the inventory gives a prevalence estimate of **1.7%**, with a conservative **95% interval of 0.35% to 7.14%**. The interval reflects in part that only 100 of the 9,000 lower-scored ads were reviewed. That stratum can account for substantial uncertainty even with only one observed violation.

## Input

Create a CSV with the header `stratum,population,reviewed,confirmed`.

- Define the eligible ads and time window before the audit. Every eligible ad belongs to exactly one stratum.
- Give each stratum a unique name and provide the number of eligible ads in it.
- Within each stratum, select ads uniformly without replacement and record the number reviewed and the number meeting the same adjudicated violation definition. The method assumes every sampled item receives an outcome.
- Include strata with zero reviews. The report leaves the overall point estimate blank and gives that stratum the full possible range of violation counts.

When the inventory consists of ads that passed automated review, the estimate is the share of passed ads with the specified violation. To measure exposure, the sampling unit needs to represent impressions. To measure the fraction of all violating ads missed by the automated system, include a representative sample of ads that were flagged and use a denominator covering both populations.

## Calculation

For a stratum with population size `N`, reviewed sample size `n`, and observed violations `x`, the estimated count is `N * x / n`. The tool adds those estimated counts and divides by the total population size. Uniform sampling within each stratum and known stratum sizes are what make this estimate suitable for unequal sampling rates. [Statistics Canada on probability and stratified sampling](https://www150.statcan.gc.ca/n1/edu/power-pouvoir/ch13/prob/5214899-eng.htm)

The intervals invert the two hypergeometric tails for each stratum. The tail error budget is `(1 - confidence) / (2 * number_of_partially_sampled_strata)`. Census strata contribute exact counts, and strata with zero observations contribute logical bounds. Summing the lower and upper counts gives a conservative interval for the total by the Bonferroni inequality. The code uses exact integer comparisons of tail probabilities and is intended for modest per-stratum review samples. The interval covers sampling variation under the stated design. Reviewer error, missing outcomes, clustering, and changes in the eligible inventory require separate handling. [Wang, *Exact Optimal Confidence Intervals for Hypergeometric Parameters*](https://doi.org/10.1080/01621459.2014.966191)

The companion Ad Review Audit project compares candidate review queues after a labeled evaluation set is available.
