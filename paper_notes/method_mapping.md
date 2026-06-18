# Method Mapping

Source PDF: `C:\Users\Daniel\Downloads\5769404.pdf`

## Equations Implemented

- Equation (1): risk-value model with expected cash flow, risk measure, risk
  price, diversification factor, and risk-free discounting.
- Equation (3): multi-period risk price from the terminal market-portfolio
  payoff compared with the risk-free payoff.
- Equation (5): uncertain-exit-price valuation.
- Equation (6): terminal exit price
  `P_exit = max(0, m * EBIT_T - D_T)`.
- Equation (7): lower semi-standard deviation
  `sqrt(E(max(E(Z)-Z, 0)^2))`.
- Equation (8): total exit price split into investor tranches.
- Equation (9): generic liquidity preference
  `max(min(P_exit, I_i), alpha_i * P_exit)`.
- Equation (10): stochastic sales path.
- Equation (11): mean-reverting EBIT-margin process.
- Equations (12)-(16): EBT, capital employed, debt, equity, and EBIT recursion.

## Case Study Inputs Used

- `T = 5`
- `R0 = 15`
- sales growth expected path linearly from `20%`, solved so `R5Plan = 25`
  exactly
- sales growth coefficient of variation `25%`
- initial EBIT margin `-1%`
- long-run EBIT margin `7.5%`
- EBIT-margin standard deviation linearly from `3%` to `1%`
- operating capital `7.5`
- initial equity `1.5`
- initial debt `6.0`
- debt interest rate `5.1%`
- risk-free rate `3%`
- market expected return `8%`
- market return standard deviation `20%`
- risk diversification factor `d = 0.5`
- exit multiple triangular distribution with min `6`, mode `8`, max `11`

## Explicit Missing Parameter

The OCR-visible paper text gives the mean-reversion formula for EBIT margin but
does not provide the numeric mean-reversion coefficient `a`. The runner records
this as an explicit missing parameter.

The strict scenario calibrates `a` while keeping the visible `3%` to `1%`
EBIT-margin shock path. The reconciliation scenario keeps the same equations but
also calibrates an EBIT-margin shock multiplier to reproduce the paper's
reported exit-price mean, standard deviation, and lower semi-standard deviation.

The paper's Table 2 semi-standard-deviation risk prices are also not reproduced
by the direct Equation (7) implementation applied to simulated terminal market
wealth. The runner saves the direct simulation and the paper-table values, then
uses the paper-table lambdas for the paper-comparison valuation.

The paper reports cumulative insolvency probability of `0.9%` but does not
disclose the exact rating/solvency rule used inside the Excel/Crystal Ball model.
The engine therefore reports multiple diagnostics:

- zero exit probability after applying Equation (6)
- terminal negative equity probability
- ever negative equity probability

## Special Rights

The text gives two descriptions:

- case-study prose: VC receives the first EUR 1m exclusively and excess is split
  in half;
- Equation (9) valuation section: investor II is treated with `I = 1` and
  `alpha = 67%`.

The engine supports both. The paper-comparison table uses Equation (9), because
that is the formula attached to the reported investor-II values. The waterfall
summary separately reports the first-1m-plus-50%-residual contract.
