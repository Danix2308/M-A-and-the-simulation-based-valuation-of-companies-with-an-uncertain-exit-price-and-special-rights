from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np
import pandas as pd


RiskMeasureName = Literal["std", "semi_std"]


@dataclass(frozen=True)
class MarketInputs:
    """Capital-market inputs used for the multi-period risk price."""

    risk_free_rate: float = 0.03
    expected_market_return: float = 0.08
    market_return_std: float = 0.20
    years: int = 5


@dataclass(frozen=True)
class OperatingInputs:
    """Company operating assumptions from the case-study process."""

    revenue_0: float = 15.0
    planned_revenue_t: float | None = 25.0
    sales_growth_start: float = 0.20
    sales_growth_terminal: float = 0.02
    sales_growth_cv: float = 0.25
    ebit_margin_0: float = -0.01
    ebit_margin_long_run: float = 0.075
    ebit_margin_reversion: float = 0.50
    ebit_margin_sigma_start: float = 0.03
    ebit_margin_sigma_terminal: float = 0.01
    ebit_margin_sigma_multiplier: float = 1.0
    equity_0: float = 1.5
    debt_0: float = 6.0
    interest_rate_debt: float = 0.051
    exit_multiple_min: float = 6.0
    exit_multiple_mode: float = 8.0
    exit_multiple_max: float = 11.0

    @property
    def capital_employed_0(self) -> float:
        return self.equity_0 + self.debt_0


@dataclass(frozen=True)
class CaseStudyInputs:
    """All inputs required to reproduce the paper's TextitAI case-study setup."""

    market: MarketInputs
    operating: OperatingInputs
    risk_diversification_factor: float = 0.50
    simulations: int = 250_000
    seed: int = 12345


@dataclass(frozen=True)
class InvestorRight:
    """A contractual exit-payoff rule used in the waterfall allocator."""

    name: str
    liquidation_preference: float = 0.0
    residual_share: float = 0.0
    priority: int = 0


@dataclass(frozen=True)
class ValueResult:
    expected_cash_flow: float
    risk_measure: float
    lambda_risk: float
    risk_diversification_factor: float
    risk_free_rate: float
    years: int
    present_value: float


@dataclass(frozen=True)
class SimulationResult:
    revenue: np.ndarray
    ebit_margin: np.ndarray
    ebit: np.ndarray
    ebt: np.ndarray
    capital_employed: np.ndarray
    debt: np.ndarray
    equity: np.ndarray
    exit_multiple: np.ndarray
    exit_price: np.ndarray
    zero_exit_probability: float
    terminal_negative_equity_probability: float
    ever_negative_equity_probability: float
    insolvency_probability: float

    def terminal_frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            {
                "revenue_t": self.revenue[:, -1],
                "ebit_margin_t": self.ebit_margin[:, -1],
                "ebit_t": self.ebit[:, -1],
                "debt_t": self.debt[:, -1],
                "equity_t": self.equity[:, -1],
                "exit_multiple": self.exit_multiple,
                "exit_price": self.exit_price,
            }
        )


def standard_deviation(values: np.ndarray) -> float:
    """Population standard deviation, matching Monte Carlo distribution moments."""

    x = np.asarray(values, dtype=float)
    return float(np.std(x, ddof=0))


def lower_semi_standard_deviation(values: np.ndarray) -> float:
    """Equation (7): sqrt(E(max(E(Z)-Z, 0)^2))."""

    x = np.asarray(values, dtype=float)
    mean_x = float(np.mean(x))
    return float(np.sqrt(np.mean(np.maximum(mean_x - x, 0.0) ** 2)))


def _risk_measure(values: np.ndarray, risk_measure: RiskMeasureName) -> float:
    if risk_measure == "std":
        return standard_deviation(values)
    if risk_measure == "semi_std":
        return lower_semi_standard_deviation(values)
    raise ValueError(f"Unknown risk measure: {risk_measure}")


def lognormal_gross_return_parameters(expected_return: float, return_std: float) -> tuple[float, float]:
    """Convert arithmetic simple-return moments to lognormal gross-return parameters."""

    gross_mean = 1.0 + expected_return
    gross_std = return_std
    sigma2 = np.log1p((gross_std / gross_mean) ** 2)
    mu = np.log(gross_mean) - 0.5 * sigma2
    return float(mu), float(np.sqrt(sigma2))


def simulate_market_terminal_gross(
    market: MarketInputs,
    simulations: int,
    seed: int,
) -> np.ndarray:
    """Simulate prod_i=1..T(1+r_M,i) used in Equation (3)."""

    mu, sigma = lognormal_gross_return_parameters(
        market.expected_market_return,
        market.market_return_std,
    )
    rng = np.random.default_rng(seed)
    annual_gross = rng.lognormal(mean=mu, sigma=sigma, size=(simulations, market.years))
    return np.prod(annual_gross, axis=1)


def multi_period_risk_price(
    market: MarketInputs,
    risk_measure: RiskMeasureName,
    simulations: int = 1_000_000,
    seed: int = 2026,
) -> float:
    """Equation (3): market excess terminal payoff per unit of terminal risk."""

    terminal_gross = simulate_market_terminal_gross(market, simulations=simulations, seed=seed)
    riskless_terminal = (1.0 + market.risk_free_rate) ** market.years
    numerator = float(np.mean(terminal_gross) - riskless_terminal)
    denominator = _risk_measure(terminal_gross, risk_measure)
    return numerator / denominator


def risk_adjusted_present_value(
    cash_flows: np.ndarray,
    lambda_risk: float,
    risk_diversification_factor: float,
    risk_free_rate: float,
    years: int,
    risk_measure: RiskMeasureName = "semi_std",
) -> ValueResult:
    """Equation (5), with Equation (7) available through risk_measure='semi_std'."""

    x = np.asarray(cash_flows, dtype=float)
    expected_cash_flow = float(np.mean(x))
    risk_quantity = _risk_measure(x, risk_measure)
    present_value = (
        expected_cash_flow - lambda_risk * risk_quantity * risk_diversification_factor
    ) / ((1.0 + risk_free_rate) ** years)
    return ValueResult(
        expected_cash_flow=expected_cash_flow,
        risk_measure=risk_quantity,
        lambda_risk=lambda_risk,
        risk_diversification_factor=risk_diversification_factor,
        risk_free_rate=risk_free_rate,
        years=years,
        present_value=float(present_value),
    )


def expected_sales_growth_path(operating: OperatingInputs, years: int) -> np.ndarray:
    """Paper case: expected growth falls linearly and matches planned terminal revenue."""

    if operating.planned_revenue_t is None:
        return np.linspace(operating.sales_growth_start, operating.sales_growth_terminal, years)

    target_ratio = operating.planned_revenue_t / operating.revenue_0
    lo, hi = -0.95, operating.sales_growth_start
    for _ in range(80):
        mid = (lo + hi) / 2.0
        path = np.linspace(operating.sales_growth_start, mid, years)
        ratio = float(np.prod(1.0 + path))
        if ratio > target_ratio:
            hi = mid
        else:
            lo = mid
    return np.linspace(operating.sales_growth_start, (lo + hi) / 2.0, years)


def ebit_margin_sigma_path(operating: OperatingInputs, years: int) -> np.ndarray:
    """Paper case: EBIT-margin uncertainty falls linearly from 3% to 1%."""

    return (
        np.linspace(operating.ebit_margin_sigma_start, operating.ebit_margin_sigma_terminal, years)
        * operating.ebit_margin_sigma_multiplier
    )


def simulate_company(case: CaseStudyInputs) -> SimulationResult:
    """Simulate the operating process from Equations (10)-(16) and exit Eq. (6)."""

    op = case.operating
    years = case.market.years
    rng = np.random.default_rng(case.seed)
    n = case.simulations

    revenue = np.zeros((n, years + 1), dtype=float)
    ebit_margin = np.zeros((n, years + 1), dtype=float)
    ebit = np.zeros((n, years + 1), dtype=float)
    ebt = np.zeros((n, years + 1), dtype=float)
    capital_employed = np.zeros((n, years + 1), dtype=float)
    debt = np.zeros((n, years + 1), dtype=float)
    equity = np.zeros((n, years + 1), dtype=float)

    revenue[:, 0] = op.revenue_0
    ebit_margin[:, 0] = op.ebit_margin_0
    ebit[:, 0] = op.revenue_0 * op.ebit_margin_0
    capital_employed[:, 0] = op.capital_employed_0
    debt[:, 0] = op.debt_0
    equity[:, 0] = op.equity_0

    expected_growth = expected_sales_growth_path(op, years)
    growth_sigma = np.abs(expected_growth) * op.sales_growth_cv
    margin_sigma = ebit_margin_sigma_path(op, years)

    for t in range(1, years + 1):
        growth_t = expected_growth[t - 1] + rng.normal(0.0, growth_sigma[t - 1], size=n)
        revenue[:, t] = np.maximum(0.0, revenue[:, t - 1] * (1.0 + growth_t))

        margin_noise_t = rng.normal(0.0, margin_sigma[t - 1], size=n)
        ebit_margin[:, t] = (
            op.ebit_margin_long_run
            + op.ebit_margin_reversion * (ebit_margin[:, t - 1] - op.ebit_margin_long_run)
            + margin_noise_t
        )
        ebit[:, t] = revenue[:, t] * ebit_margin[:, t]

        ebt[:, t] = ebit[:, t] - debt[:, t - 1] * op.interest_rate_debt
        capital_employed[:, t] = revenue[:, t] / op.revenue_0 * op.capital_employed_0
        debt[:, t] = debt[:, t - 1] - ebt[:, t] + capital_employed[:, t] - capital_employed[:, t - 1]
        equity[:, t] = equity[:, t - 1] + ebt[:, t]

    exit_multiple = rng.triangular(
        op.exit_multiple_min,
        op.exit_multiple_mode,
        op.exit_multiple_max,
        size=n,
    )
    raw_exit_price = exit_multiple * ebit[:, -1] - debt[:, -1]
    exit_price = np.maximum(0.0, raw_exit_price)
    zero_exit_probability = float(np.mean(raw_exit_price <= 0.0))
    terminal_negative_equity_probability = float(np.mean(equity[:, -1] < 0.0))
    ever_negative_equity_probability = float(np.mean(np.any(equity < 0.0, axis=1)))

    return SimulationResult(
        revenue=revenue,
        ebit_margin=ebit_margin,
        ebit=ebit,
        ebt=ebt,
        capital_employed=capital_employed,
        debt=debt,
        equity=equity,
        exit_multiple=exit_multiple,
        exit_price=exit_price,
        zero_exit_probability=zero_exit_probability,
        terminal_negative_equity_probability=terminal_negative_equity_probability,
        ever_negative_equity_probability=ever_negative_equity_probability,
        insolvency_probability=zero_exit_probability,
    )


def generic_liquidity_preference_payoff(
    exit_price: np.ndarray,
    investment: float,
    share: float,
) -> np.ndarray:
    """Equation (9): max(min(P_exit, I_i), alpha_i * P_exit)."""

    p = np.asarray(exit_price, dtype=float)
    return np.maximum(np.minimum(p, investment), share * p)


def allocate_waterfall(exit_price: np.ndarray, rights: list[InvestorRight]) -> pd.DataFrame:
    """Allocate exit proceeds with ordered preferences, then residual pro-rata shares."""

    p = np.asarray(exit_price, dtype=float)
    remaining = p.copy()
    payoffs = {right.name: np.zeros_like(p) for right in rights}

    for right in sorted(rights, key=lambda r: r.priority):
        if right.liquidation_preference <= 0:
            continue
        preference_payoff = np.minimum(remaining, right.liquidation_preference)
        payoffs[right.name] += preference_payoff
        remaining = remaining - preference_payoff

    for right in rights:
        payoffs[right.name] += right.residual_share * remaining

    return pd.DataFrame(payoffs)


def sales_multiple_value(revenue_0: float, sales_multiple: float, debt_0: float) -> float:
    """Traditional comparison valuation VA1 = m_R * R_0 - D_0."""

    return float(sales_multiple * revenue_0 - debt_0)


def capm_planned_exit_value(
    planned_ebit_t: float,
    exit_multiple: float,
    debt_0: float,
    risk_free_rate: float,
    beta: float,
    expected_market_return: float,
    years: int,
) -> float:
    """Traditional comparison valuation VA2 from the planned exit price and CAPM rate."""

    cost_of_capital = risk_free_rate + beta * (expected_market_return - risk_free_rate)
    return float(planned_ebit_t * exit_multiple / ((1.0 + cost_of_capital) ** years) - debt_0)


def case_study_inputs(
    *,
    simulations: int = 250_000,
    seed: int = 12345,
    ebit_margin_reversion: float = 0.50,
    ebit_margin_sigma_multiplier: float = 1.0,
) -> CaseStudyInputs:
    """Convenience constructor for the TextitAI case study."""

    return CaseStudyInputs(
        market=MarketInputs(),
        operating=OperatingInputs(
            ebit_margin_reversion=ebit_margin_reversion,
            ebit_margin_sigma_multiplier=ebit_margin_sigma_multiplier,
        ),
        simulations=simulations,
        seed=seed,
    )


def value_by_measure(
    cash_flows: np.ndarray,
    market: MarketInputs,
    risk_diversification_factor: float,
    risk_measure: RiskMeasureName,
    lambda_risk: float | None = None,
    simulations_for_lambda: int = 1_000_000,
    seed_for_lambda: int = 2026,
) -> ValueResult:
    """Convenience wrapper that estimates lambda when it is not supplied."""

    if lambda_risk is None:
        lambda_risk = multi_period_risk_price(
            market,
            risk_measure=risk_measure,
            simulations=simulations_for_lambda,
            seed=seed_for_lambda,
        )
    return risk_adjusted_present_value(
        cash_flows,
        lambda_risk=lambda_risk,
        risk_diversification_factor=risk_diversification_factor,
        risk_free_rate=market.risk_free_rate,
        years=market.years,
        risk_measure=risk_measure,
    )


def summarize_value_result(name: str, result: ValueResult) -> dict[str, float | str]:
    return {
        "name": name,
        "expected_cash_flow": result.expected_cash_flow,
        "risk_measure": result.risk_measure,
        "lambda_risk": result.lambda_risk,
        "risk_diversification_factor": result.risk_diversification_factor,
        "risk_free_rate": result.risk_free_rate,
        "years": result.years,
        "present_value": result.present_value,
    }


def distribution_summary(values: np.ndarray) -> dict[str, float]:
    x = np.asarray(values, dtype=float)
    return {
        "mean": float(np.mean(x)),
        "std": standard_deviation(x),
        "semi_std": lower_semi_standard_deviation(x),
        "p05": float(np.quantile(x, 0.05)),
        "p15": float(np.quantile(x, 0.15)),
        "p50": float(np.quantile(x, 0.50)),
        "p85": float(np.quantile(x, 0.85)),
        "p95": float(np.quantile(x, 0.95)),
    }


def calibrate_ebit_margin_reversion(
    target_exit_mean: float,
    target_exit_std: float,
    target_exit_semi_std: float,
    grid: np.ndarray | None = None,
    simulations: int = 120_000,
    seed: int = 12345,
) -> pd.DataFrame:
    """Search the undocumented mean-reversion coefficient against reported moments."""

    if grid is None:
        grid = np.linspace(0.0, 0.95, 40)

    rows = []
    for a in grid:
        case = case_study_inputs(
            simulations=simulations,
            seed=seed,
            ebit_margin_reversion=float(a),
        )
        sim = simulate_company(case)
        summary = distribution_summary(sim.exit_price)
        err = (
            (summary["mean"] - target_exit_mean) ** 2
            + (summary["std"] - target_exit_std) ** 2
            + (summary["semi_std"] - target_exit_semi_std) ** 2
        )
        rows.append(
            {
                "ebit_margin_reversion": float(a),
                "exit_mean": summary["mean"],
                "exit_std": summary["std"],
                "exit_semi_std": summary["semi_std"],
                "insolvency_probability": sim.insolvency_probability,
                "squared_error_to_paper_moments": float(err),
            }
        )
    return pd.DataFrame(rows).sort_values("squared_error_to_paper_moments")


def calibrate_operating_moments(
    target_exit_mean: float,
    target_exit_std: float,
    target_exit_semi_std: float,
    reversion_grid: np.ndarray | None = None,
    margin_sigma_multiplier_grid: np.ndarray | None = None,
    simulations: int = 60_000,
    seed: int = 12345,
) -> pd.DataFrame:
    """Search ambiguous operating parameters against reported exit-price moments."""

    if reversion_grid is None:
        reversion_grid = np.linspace(0.0, 0.8, 17)
    if margin_sigma_multiplier_grid is None:
        margin_sigma_multiplier_grid = np.linspace(1.0, 3.0, 17)

    rows = []
    for a in reversion_grid:
        for sigma_multiplier in margin_sigma_multiplier_grid:
            case = case_study_inputs(
                simulations=simulations,
                seed=seed,
                ebit_margin_reversion=float(a),
                ebit_margin_sigma_multiplier=float(sigma_multiplier),
            )
            sim = simulate_company(case)
            summary = distribution_summary(sim.exit_price)
            err = (
                (summary["mean"] - target_exit_mean) ** 2
                + (summary["std"] - target_exit_std) ** 2
                + (summary["semi_std"] - target_exit_semi_std) ** 2
            )
            rows.append(
                {
                    "ebit_margin_reversion": float(a),
                    "ebit_margin_sigma_multiplier": float(sigma_multiplier),
                    "exit_mean": summary["mean"],
                    "exit_std": summary["std"],
                    "exit_semi_std": summary["semi_std"],
                    "insolvency_probability": sim.insolvency_probability,
                    "squared_error_to_paper_moments": float(err),
                }
            )
    return pd.DataFrame(rows).sort_values("squared_error_to_paper_moments")
