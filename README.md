# PE Quant Valuation Engine

This side-work folder implements the valuation engine from:

Werner Gleissner, Marco Wolfrum, and Gregor Dorfleitner, **M&A and the
simulation-based valuation of companies with an uncertain exit price and
special rights**.

The purpose is practical: enter operating assumptions, simulate the uncertain
exit price, apply the paper's incomplete-replication valuation equation, and
value the company or each investor's contractual exit payoff.

## What The Engine Does

1. Simulates the company's operating path using the paper's equations:
   sales growth, mean-reverting EBIT margin, EBT, capital employed, debt,
   equity, and terminal EBIT.
2. Simulates the terminal exit price:
   `P_exit = max(0, m * EBIT_T - D_T)`.
3. Computes risk measures:
   standard deviation and lower semi-standard deviation.
4. Computes the multi-period market risk price from simulated lognormal market
   returns.
5. Applies the valuation equation:
   `V = (E(P_exit) - lambda * R(P_exit) * d) / (1 + rf)^T`.
6. Values shareholder rights using the paper's generic liquidity-preference
   rule and a more explicit waterfall allocator.

## Important Replication Notes

The paper gives the mean-reverting EBIT-margin equation but does not disclose
the numeric mean-reversion coefficient `a`. The runner therefore performs a
transparent one-dimensional calibration against the paper's reported exit-price
moments. That calibration output is saved in:

`results/ebit_margin_reversion_calibration.csv`

The final runner reports two scenarios:

- `printed_inputs`: visible PDF inputs only, plus calibrated `a`.
- `moment_matched_to_paper_figures`: same equations, but with a calibrated
  EBIT-margin shock multiplier to reconcile the paper's reported Figure 3
  moments.

This is not hidden inside the model. It is documented as a missing/ambiguous
paper parameter.

There is also a second ambiguity: directly simulating the semi-standard
deviation lambda from Equation (3) and Equation (7) gives a higher value than
the paper's Table 2. The runner saves both the simulated values and the paper's
table values in `results/risk_price_table.csv`; the official paper-comparison
valuation uses the paper-table values.

The paper gives `R5Plan = 25`; the engine solves the linear growth endpoint so
the deterministic planned path hits that value exactly. The paper also reports
`0.9%` cumulative insolvency without disclosing the internal solvency/rating
rule, so the outputs include zero-exit and negative-equity diagnostics.

## Run

To reproduce the paper case-study comparison from this folder:

```powershell
$env:PYTHONPATH = ".\src"
python .\run_case_study.py
```

To run the engine from an editable JSON input file:

```powershell
$env:PYTHONPATH = ".\src"
python .\run_from_json.py .\inputs\textitai_case_study.json
```

Outputs are written to `results/`:

- `case_study_comparison.csv`
- `valuation_summary.csv`
- `risk_price_table.csv`
- `traditional_method_comparison.csv`
- `waterfall_contract_summary.csv`
- `ebit_margin_reversion_calibration.csv`
- `operating_moment_calibration.csv`
- `run_summary.md`

The JSON runner writes its outputs under `results/<input-name>/`.

## Test

```powershell
$env:PYTHONPATH = ".\src"
python -m unittest discover -s tests
```

## Units

The case study uses millions of euros, matching the paper's numerical examples.
