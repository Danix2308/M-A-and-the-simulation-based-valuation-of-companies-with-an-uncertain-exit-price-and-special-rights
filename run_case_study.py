from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from pe_quant_engine.core import (
    InvestorRight,
    allocate_waterfall,
    calibrate_ebit_margin_reversion,
    calibrate_operating_moments,
    capm_planned_exit_value,
    case_study_inputs,
    distribution_summary,
    generic_liquidity_preference_payoff,
    multi_period_risk_price,
    risk_adjusted_present_value,
    sales_multiple_value,
    simulate_company,
    summarize_value_result,
)


ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"


PAPER_TARGETS = {
    "exit_mean": 9.7,
    "exit_std": 8.2,
    "exit_semi_std": 5.1,
    "lambda_std_t5": 0.49,
    "lambda_semi_t5": 0.60,
    "value_std": 6.6,
    "value_semi": 7.0,
    "investor_ii_expected": 6.5,
    "investor_ii_semi_std": 3.45,
    "investor_ii_value": 4.7,
    "investor_i_expected": 3.2,
    "investor_i_semi_std": 1.75,
    "investor_i_value": 2.3,
    "insolvency_probability": 0.009,
}


def _risk_price_table(simulations: int, seed: int) -> pd.DataFrame:
    paper_std = {1: 0.25, 2: 0.34, 3: 0.41, 4: 0.45, 5: 0.49}
    paper_semi = {1: 0.33, 2: 0.44, 3: 0.51, 4: 0.57, 5: 0.60}
    rows = []
    for years in range(1, 6):
        case = case_study_inputs(simulations=1, seed=seed)
        market = case.market.__class__(
            risk_free_rate=case.market.risk_free_rate,
            expected_market_return=case.market.expected_market_return,
            market_return_std=case.market.market_return_std,
            years=years,
        )
        rows.append(
            {
                "years": years,
                "lambda_std": multi_period_risk_price(
                    market,
                    "std",
                    simulations=simulations,
                    seed=seed + years,
                ),
                "lambda_semi_std": multi_period_risk_price(
                    market,
                    "semi_std",
                    simulations=simulations,
                    seed=seed + 100 + years,
                ),
                "paper_table_lambda_std": paper_std[years],
                "paper_table_lambda_semi_std": paper_semi[years],
            }
        )
    return pd.DataFrame(rows)


def _comparison_frame(rows: list[dict[str, float | str]]) -> pd.DataFrame:
    df = pd.DataFrame(rows)
    df["absolute_error"] = df["engine_value"] - df["paper_value"]
    df["relative_error_pct"] = np.where(
        df["paper_value"].abs() > 1e-12,
        100.0 * df["absolute_error"] / df["paper_value"],
        np.nan,
    )
    return df


def _scenario_outputs(
    scenario: str,
    *,
    ebit_margin_reversion: float,
    ebit_margin_sigma_multiplier: float,
    simulations: int,
    seed: int,
    lambda_std: float,
    lambda_semi: float,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    case = case_study_inputs(
        simulations=simulations,
        seed=seed,
        ebit_margin_reversion=ebit_margin_reversion,
        ebit_margin_sigma_multiplier=ebit_margin_sigma_multiplier,
    )
    sim = simulate_company(case)

    value_std = risk_adjusted_present_value(
        sim.exit_price,
        lambda_risk=lambda_std,
        risk_diversification_factor=case.risk_diversification_factor,
        risk_free_rate=case.market.risk_free_rate,
        years=case.market.years,
        risk_measure="std",
    )
    value_semi = risk_adjusted_present_value(
        sim.exit_price,
        lambda_risk=lambda_semi,
        risk_diversification_factor=case.risk_diversification_factor,
        risk_free_rate=case.market.risk_free_rate,
        years=case.market.years,
        risk_measure="semi_std",
    )

    generic_vc_payoff = generic_liquidity_preference_payoff(
        sim.exit_price,
        investment=1.0,
        share=0.67,
    )
    generic_founder_payoff = sim.exit_price - generic_vc_payoff
    vc_value = risk_adjusted_present_value(
        generic_vc_payoff,
        lambda_risk=lambda_semi,
        risk_diversification_factor=case.risk_diversification_factor,
        risk_free_rate=case.market.risk_free_rate,
        years=case.market.years,
        risk_measure="semi_std",
    )
    founder_value = risk_adjusted_present_value(
        generic_founder_payoff,
        lambda_risk=lambda_semi,
        risk_diversification_factor=case.risk_diversification_factor,
        risk_free_rate=case.market.risk_free_rate,
        years=case.market.years,
        risk_measure="semi_std",
    )

    waterfall = allocate_waterfall(
        sim.exit_price,
        [
            InvestorRight("venture_capital_waterfall", liquidation_preference=1.0, residual_share=0.5),
            InvestorRight("founder_waterfall", liquidation_preference=0.0, residual_share=0.5),
        ],
    )
    waterfall_summary = pd.DataFrame(
        [
            {"scenario": scenario, "payoff_rule": col, **distribution_summary(waterfall[col].to_numpy())}
            for col in waterfall.columns
        ]
    )

    rows = [
        {
            "scenario": scenario,
            "metric": "ebit_margin_reversion",
            "engine_value": ebit_margin_reversion,
            "paper_value": np.nan,
            "note": "Paper gives mean-reversion equation but not this numeric coefficient.",
        },
        {
            "scenario": scenario,
            "metric": "ebit_margin_sigma_multiplier",
            "engine_value": ebit_margin_sigma_multiplier,
            "paper_value": np.nan,
            "note": "1.0 means printed 3%-to-1% margin shock path; other values are moment reconciliation.",
        },
        {
            "scenario": scenario,
            "metric": "exit_price_mean",
            "engine_value": float(np.mean(sim.exit_price)),
            "paper_value": PAPER_TARGETS["exit_mean"],
            "note": "Figure 3 and Section IV.2.",
        },
        {
            "scenario": scenario,
            "metric": "exit_price_std",
            "engine_value": float(distribution_summary(sim.exit_price)["std"]),
            "paper_value": PAPER_TARGETS["exit_std"],
            "note": "Figure 3 and Section IV.2.",
        },
        {
            "scenario": scenario,
            "metric": "exit_price_lower_semi_std",
            "engine_value": float(distribution_summary(sim.exit_price)["semi_std"]),
            "paper_value": PAPER_TARGETS["exit_semi_std"],
            "note": "Paper says 5.2 earlier and 5.1 later; comparison uses 5.1 from valuation section.",
        },
        {
            "scenario": scenario,
            "metric": "zero_exit_probability",
            "engine_value": sim.zero_exit_probability,
            "paper_value": PAPER_TARGETS["insolvency_probability"],
            "note": "Raw exit price <= 0 before liability clipping; paper calls zero mass insolvency-related.",
        },
        {
            "scenario": scenario,
            "metric": "terminal_negative_equity_probability",
            "engine_value": sim.terminal_negative_equity_probability,
            "paper_value": PAPER_TARGETS["insolvency_probability"],
            "note": "Alternative balance-sheet insolvency proxy; PDF does not disclose the exact rating rule.",
        },
        {
            "scenario": scenario,
            "metric": "ever_negative_equity_probability",
            "engine_value": sim.ever_negative_equity_probability,
            "paper_value": PAPER_TARGETS["insolvency_probability"],
            "note": "Alternative pathwise insolvency proxy; PDF does not disclose the exact rating rule.",
        },
        {
            "scenario": scenario,
            "metric": "company_value_std",
            "engine_value": value_std.present_value,
            "paper_value": PAPER_TARGETS["value_std"],
            "note": "Equation (18), using paper Table 1 lambda.",
        },
        {
            "scenario": scenario,
            "metric": "company_value_semi_std",
            "engine_value": value_semi.present_value,
            "paper_value": PAPER_TARGETS["value_semi"],
            "note": "Section IV.3.b, using paper Table 2 lambda.",
        },
        {
            "scenario": scenario,
            "metric": "investor_ii_expected_generic_eq9",
            "engine_value": vc_value.expected_cash_flow,
            "paper_value": PAPER_TARGETS["investor_ii_expected"],
            "note": "Uses Equation (9) with I=1 and alpha=67%.",
        },
        {
            "scenario": scenario,
            "metric": "investor_ii_semi_std_generic_eq9",
            "engine_value": vc_value.risk_measure,
            "paper_value": PAPER_TARGETS["investor_ii_semi_std"],
            "note": "Uses Equation (9) with I=1 and alpha=67%.",
        },
        {
            "scenario": scenario,
            "metric": "investor_ii_value_generic_eq9",
            "engine_value": vc_value.present_value,
            "paper_value": PAPER_TARGETS["investor_ii_value"],
            "note": "Equation (19), using paper Table 2 lambda.",
        },
        {
            "scenario": scenario,
            "metric": "investor_i_expected_generic_residual",
            "engine_value": founder_value.expected_cash_flow,
            "paper_value": PAPER_TARGETS["investor_i_expected"],
            "note": "Residual after Equation (9) payoff.",
        },
        {
            "scenario": scenario,
            "metric": "investor_i_semi_std_generic_residual",
            "engine_value": founder_value.risk_measure,
            "paper_value": PAPER_TARGETS["investor_i_semi_std"],
            "note": "Residual after Equation (9) payoff.",
        },
        {
            "scenario": scenario,
            "metric": "investor_i_value_generic_residual",
            "engine_value": founder_value.present_value,
            "paper_value": PAPER_TARGETS["investor_i_value"],
            "note": "Residual after Equation (9) payoff.",
        },
    ]
    case_summary = _comparison_frame(rows)

    value_summary = pd.DataFrame(
        [
            {"scenario": scenario, **summarize_value_result("company_std", value_std)},
            {"scenario": scenario, **summarize_value_result("company_semi_std", value_semi)},
            {"scenario": scenario, **summarize_value_result("investor_ii_generic_eq9", vc_value)},
            {"scenario": scenario, **summarize_value_result("investor_i_generic_residual", founder_value)},
        ]
    )
    terminal = sim.terminal_frame()
    terminal.insert(0, "scenario", scenario)
    return case_summary, value_summary, waterfall_summary, terminal


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)

    calibration = calibrate_ebit_margin_reversion(
        target_exit_mean=PAPER_TARGETS["exit_mean"],
        target_exit_std=PAPER_TARGETS["exit_std"],
        target_exit_semi_std=PAPER_TARGETS["exit_semi_std"],
        simulations=90_000,
        seed=12345,
    )
    calibration.to_csv(RESULTS / "ebit_margin_reversion_calibration.csv", index=False)
    best_a = float(calibration.iloc[0]["ebit_margin_reversion"])

    moment_calibration = calibrate_operating_moments(
        target_exit_mean=PAPER_TARGETS["exit_mean"],
        target_exit_std=PAPER_TARGETS["exit_std"],
        target_exit_semi_std=PAPER_TARGETS["exit_semi_std"],
        simulations=55_000,
        seed=12345,
    )
    moment_calibration.to_csv(RESULTS / "operating_moment_calibration.csv", index=False)
    best_moment = moment_calibration.iloc[0]

    risk_prices = _risk_price_table(simulations=1_000_000, seed=2026)
    risk_prices.to_csv(RESULTS / "risk_price_table.csv", index=False)
    lambda_std = PAPER_TARGETS["lambda_std_t5"]
    lambda_semi = PAPER_TARGETS["lambda_semi_t5"]

    strict_summary, strict_values, strict_waterfall, strict_terminal = _scenario_outputs(
        "printed_inputs",
        ebit_margin_reversion=best_a,
        ebit_margin_sigma_multiplier=1.0,
        simulations=350_000,
        seed=777,
        lambda_std=lambda_std,
        lambda_semi=lambda_semi,
    )
    matched_summary, matched_values, matched_waterfall, matched_terminal = _scenario_outputs(
        "moment_matched_to_paper_figures",
        ebit_margin_reversion=float(best_moment["ebit_margin_reversion"]),
        ebit_margin_sigma_multiplier=float(best_moment["ebit_margin_sigma_multiplier"]),
        simulations=350_000,
        seed=888,
        lambda_std=lambda_std,
        lambda_semi=lambda_semi,
    )

    case_summary = pd.concat([strict_summary, matched_summary], ignore_index=True)
    case_summary.to_csv(RESULTS / "case_study_comparison.csv", index=False)
    value_summary = pd.concat([strict_values, matched_values], ignore_index=True)
    value_summary.to_csv(RESULTS / "valuation_summary.csv", index=False)
    waterfall_summary = pd.concat([strict_waterfall, matched_waterfall], ignore_index=True)
    waterfall_summary.to_csv(RESULTS / "waterfall_contract_summary.csv", index=False)
    pd.concat([strict_terminal, matched_terminal], ignore_index=True).head(20_000).to_csv(
        RESULTS / "terminal_simulation_sample.csv",
        index=False,
    )

    traditional = pd.DataFrame(
        [
            {
                "method": "sales_multiple_va1",
                "value": sales_multiple_value(
                    revenue_0=15.0,
                    sales_multiple=0.7,
                    debt_0=6.0,
                ),
                "paper_value": 4.5,
            },
            {
                "method": "capm_planned_exit_va2",
                "value": capm_planned_exit_value(
                    planned_ebit_t=25.0 * 0.075,
                    exit_multiple=8.0,
                    debt_0=6.0,
                    risk_free_rate=0.03,
                    beta=1.8,
                    expected_market_return=0.08,
                    years=5,
                ),
                "paper_value": 2.5,
            },
        ]
    )
    traditional["absolute_error"] = traditional["value"] - traditional["paper_value"]
    traditional.to_csv(RESULTS / "traditional_method_comparison.csv", index=False)

    markdown = [
        "# TextitAI Case Study Run",
        "",
        "- scenarios: printed_inputs and moment_matched_to_paper_figures",
        f"- printed-input EBIT margin reversion: {best_a:.6f}",
        f"- matched EBIT margin reversion: {float(best_moment['ebit_margin_reversion']):.6f}",
        f"- matched EBIT margin sigma multiplier: {float(best_moment['ebit_margin_sigma_multiplier']):.6f}",
        f"- valuation lambda std T=5 from paper Table 1: {lambda_std:.6f}",
        f"- valuation lambda semi-std T=5 from paper Table 2: {lambda_semi:.6f}",
        "",
        "## Core Outputs",
        "",
        "```text",
        case_summary.to_string(index=False),
        "```",
        "",
        "## Traditional Comparison",
        "",
        "```text",
        traditional.to_string(index=False),
        "```",
    ]
    (RESULTS / "run_summary.md").write_text("\n".join(markdown), encoding="utf-8")


if __name__ == "__main__":
    main()
