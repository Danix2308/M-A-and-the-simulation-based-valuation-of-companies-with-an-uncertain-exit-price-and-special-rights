# Implementation Audit

This file records the question-and-check loop used while building the engine.
The goal was not to make the code look clever; it was to ask whether it really
implements the paper's model.

## Step 1 - Valuation Equation

Questions asked after implementation:

1. Does `risk_adjusted_present_value` implement the paper's Equation (5)?
2. Is the risk discount applied before risk-free discounting?
3. Is the risk-diversification factor `d` multiplying only the risk term?
4. Are cash-flow units left unchanged rather than converted silently?
5. Does the code support both standard deviation and lower semi-standard
   deviation?

Answer after re-reading the PDF:

The implementation matches Equation (5):

`V = (E(P_exit) - lambda * R(P_exit) * d) / (1 + rf)^T`.

The test `test_equation_five_present_value` checks the ordering directly. No
correction was needed.

## Step 2 - Risk Measures And Market Lambda

Questions asked after implementation:

1. Does the lower semi-standard deviation match Equation (7)?
2. Does lambda use terminal market wealth as in Equation (3)?
3. Are annual market returns treated as i.i.d. lognormal?
4. Do the simulated lambda values reproduce Table 1 and Table 2?
5. If Table 2 does not match, should the code override the equation?

Answer after re-reading the PDF:

The standard-deviation lambda reproduces Table 1 almost exactly. The direct
Equation (7) interpretation for market terminal wealth produces semi-standard
deviation lambda values materially above Table 2. For `T=5`, the direct
simulation gives about `0.845`, while the paper table says `0.60`.

Correction made:

The engine keeps the literal Equation (7) implementation. The case-study runner
also saves the paper's reported Table 1 and Table 2 lambda values, and uses the
paper-table values for the official paper comparison.

## Step 3 - Operating Simulation

Questions asked after implementation:

1. Does revenue follow Equation (10), with expected growth and a normal shock?
2. Is sales growth expected to decline from `20%` to terminal `2%` over five
   years?
3. Does EBIT margin follow the mean-reverting Equation (11)?
4. Are EBT, capital employed, debt, equity, and EBIT updated according to
   Equations (12)-(16)?
5. Is terminal exit price clipped at zero according to Equation (6)?
6. Does the printed-input run reproduce Figure 3 moments?

Answer after re-reading the PDF:

The recursion follows Equations (10)-(16). The visible PDF text does not disclose
the numeric EBIT-margin mean-reversion coefficient `a`. With the printed
volatility inputs, the model under-reproduces the paper's reported exit-price
dispersion.

Correction made:

The code now reports two scenarios:

- `printed_inputs`: uses the visible `3%` to `1%` EBIT-margin shock path.
- `moment_matched_to_paper_figures`: keeps the same equations but calibrates
  the missing/ambiguous operating parameters to the paper's reported exit-price
  mean, standard deviation, and lower semi-standard deviation.

## Step 4 - Special Rights

Questions asked after implementation:

1. Does the code implement Equation (9)?
2. Does the code also support the prose contract: first EUR 1m to VC, excess
   split half and half?
3. Which rule should be used for the paper's investor-II comparison?
4. Do investor payoffs add back to total exit price where a full waterfall is
   used?
5. Are investor tranches valued with the same risk-value equation as the whole
   company?

Answer after re-reading the PDF:

The text contains a tension. The prose says the VC gets the first EUR 1m and
then half the excess. The valuation section says investor II has `I=1` and
`alpha=67%`, and Equation (9) is used for the reported investor-II value.

Correction made:

Both are implemented. The paper-comparison table uses Equation (9) with
`I=1` and `alpha=67%`. The separate `waterfall_contract_summary.csv` reports
the prose waterfall.

## Step 5 - Traditional Comparisons

Questions asked after implementation:

1. Does the sales multiple valuation reproduce `0.7 * 15 - 6 = 4.5`?
2. Does the CAPM comparison use `beta=1.8` and `c=12%`?
3. Does it discount `1.875 * 8` for five years and subtract debt?
4. Are these clearly marked as comparison methods rather than part of the new
   model?
5. Are their results saved separately?

Answer after re-reading the PDF:

The traditional comparisons match the paper. They are saved in
`traditional_method_comparison.csv`.

## Step 6 - Final Consistency Check

Questions asked after the final run:

1. Does the strict printed-input scenario remain visible?
2. Is the moment-matched scenario labeled as reconciliation rather than a
   disclosed paper parameter?
3. Are generated CSVs enough to audit every result?
4. Do unit tests cover the core formulas?
5. Are the remaining mismatches disclosed?

Answer:

Yes. The final output keeps both scenarios. The reconciled scenario gets close
to the main reported paper values:

- exit mean: engine `9.71` vs paper `9.7`
- exit standard deviation: engine `8.01` vs paper `8.2`
- exit lower semi-standard deviation: engine `5.10` vs paper `5.1`
- company semi-standard-deviation value: engine `7.06` vs paper `7.0`
- investor-II value: engine `4.74` vs paper `4.7`
- investor-I value: engine `2.32` vs paper `2.3`

Remaining unresolved issue:

The paper reports a cumulative insolvency probability of `0.9%`. Under the
implemented Equation (6), the moment-matched scenario has a much larger
frequency of raw negative exit prices before zero clipping. This suggests the
paper's insolvency probability is calculated with a different solvency definition
inside the Excel/Crystal Ball model, or the PDF omits an additional solvency
rule. The engine does not hide this mismatch.

## Step 7 - Second Accuracy Question Round

Prompt: after the first build, start another question round and re-read the PDF
for each question until no further accuracy questions remain.

### Q1. Did the sales-growth path match the paper's planned `R5 = 25`?

PDF re-read:

The paper states `R0 = 15`, prior growth `g0 = 20%`, a linear decrease in the
growth rate toward the terminal period, and `R5Plan = 25`.

Code finding:

The first implementation used a linear path from `20%` to `2%`, which gave
`R5 = 25.0684`, close but not exact.

Correction:

`expected_sales_growth_path` now solves the terminal growth endpoint so the
linear path hits `planned_revenue_t = 25.0` exactly. A unit test checks this.

### Q2. Is the EBIT-margin mean reversion direction correct?

PDF re-read:

Equation (11) defines EBIT margin as long-run EBITM plus `a` times the previous
deviation from long-run EBITM, plus a shock.

Code finding:

The implementation matches that direction. The missing numeric coefficient `a`
is still not disclosed in the PDF.

Correction:

No formula change. The calibration remains explicitly documented.

### Q3. Are EBT, capital employed, debt, equity, and EBIT recursive equations correct?

PDF re-read:

Equations (12)-(16) define EBT, capital employed proportional to sales, debt
change from retained EBT and investment needs, equity accumulation, and EBIT.

Code finding:

The implementation follows these equations and allows negative net debt, as the
paper explicitly permits.

Correction:

No change.

### Q4. Should the core semi-standard-deviation lambda be forced to Table 2?

PDF re-read:

Equation (7) defines lower semi-standard deviation, and Table 2 reports simulated
semi-standard-deviation lambdas.

Code finding:

Direct Equation (7) simulation matches the formula but not Table 2. Table 1 is
matched almost exactly, so the market-return parameterization is not the issue.

Correction:

No change to the core risk formula. The case-study comparison uses the paper's
Table 2 lambda and saves the direct simulation beside it.

### Q5. Which investor-rights formula should be used for the reported investor values?

PDF re-read:

Equation (9) gives `max(min(P_exit, I_i), alpha_i * P_exit)`. The valuation
section reports investor II with `I = 1` and `alpha = 67%`.

Code finding:

The paper comparison uses Equation (9). The prose waterfall is separate.

Correction:

No change.

### Q6. Is the insolvency probability fully identified?

PDF re-read:

The paper says the high zero mass reflects possible insolvency and separately
reports cumulative insolvency of `0.9%`.

Code finding:

Zero-exit probability and balance-sheet negative-equity probabilities do not
jointly reproduce the paper's `0.9%` once the exit moments are matched.

Correction:

The simulation result now reports:

- `zero_exit_probability`
- `terminal_negative_equity_probability`
- `ever_negative_equity_probability`

The output table no longer treats one hidden definition as fully identified.

### Q7. Are lognormal market returns parameterized correctly?

PDF re-read:

The paper says market returns are lognormal with expected value `8%` and
standard deviation `20%`, and notes that lognormal parameters are not the same
as arithmetic moments.

Code finding:

The conversion from arithmetic moments to lognormal gross-return parameters
matches Table 1 across periods.

Correction:

No change.

### Q8. Is the triangular exit multiple correct and independent?

PDF re-read:

The paper specifies min `6`, mode `8`, max `11`, triangular distribution,
independent of other variables.

Code finding:

The implementation does exactly this.

Correction:

No change.

### Q9. Are the valuation and comparison formulas discounted correctly?

PDF re-read:

Equation (18), Equation (19), VA1, and VA2 all confirm the discounting and
comparison formulas.

Code finding:

The implementation matches the paper and the tests cover the traditional
comparison formulas.

Correction:

No change.

### Q10. Is it a reusable engine or only a hard-coded replication?

PDF re-read:

The model is described as an input-driven valuation procedure: estimate
operating distributions, simulate exit price, then value the distribution.

Code finding:

The first version was more of a case-study runner than a reusable input engine.

Correction:

Added `run_from_json.py` and `inputs/textitai_case_study.json`, so assumptions
can be edited without changing source code.

### Q11. Is semi-standard deviation applied to clipped exit price?

PDF re-read:

Equation (17) applies the lower semi-standard deviation to
`max(0, m * EBIT_T - D_T)`.

Code finding:

The engine values `sim.exit_price`, the clipped distribution, and only uses raw
negative exit values for diagnostics.

Correction:

No change.

### Q12. Are simulation settings transparent?

PDF re-read:

The paper says the simulation was done in Microsoft Excel with Crystal Ball, but
does not disclose seed or trial count.

Code finding:

The scripts expose `simulations` and `seed`; the JSON runner also exposes lambda
simulation settings if paper-table lambdas are not supplied.

Correction:

No formula change.

## No Further Accuracy Questions Remaining

After the second round, the remaining uncertainties are not code questions but
paper-disclosure limits:

1. the missing EBIT-margin mean-reversion coefficient `a`;
2. the interpretation gap between Equation (7) and the reported Table 2
   semi-standard-deviation lambdas;
3. the hidden solvency/rating rule behind the reported `0.9%` insolvency
   probability;
4. the Excel/Crystal Ball random stream and number of trials.

The engine now exposes these instead of hiding them.
