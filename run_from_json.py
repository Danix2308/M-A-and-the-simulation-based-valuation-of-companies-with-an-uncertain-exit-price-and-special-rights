from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from pe_quant_engine.core import (
    CaseStudyInputs,
    InvestorRight,
    MarketInputs,
    OperatingInputs,
    allocate_waterfall,
    distribution_summary,
    generic_liquidity_preference_payoff,
    multi_period_risk_price,
    risk_adjusted_present_value,
    simulate_company,
    summarize_value_result,
)


ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"


def _load_case(path: Path) -> tuple[str, CaseStudyInputs, dict]:
    config = json.loads(path.read_text(encoding="utf-8"))
    market = MarketInputs(**config.get("market", {}))
    operating = OperatingInputs(**config.get("operating", {}))
    case = CaseStudyInputs(
        market=market,
        operating=operating,
        risk_diversification_factor=float(config.get("risk_diversification_factor", 0.5)),
        simulations=int(config.get("simulations", 250_000)),
        seed=int(config.get("seed", 12345)),
    )
    return str(config.get("name", path.stem)), case, config


def _lambda_for(config: dict, market: MarketInputs, risk_measure: str) -> float:
    lambda_config = config.get("lambda", {})
    if risk_measure in lambda_config:
        return float(lambda_config[risk_measure])
    return multi_period_risk_price(
        market,
        risk_measure=risk_measure,  # type: ignore[arg-type]
        simulations=int(config.get("lambda_simulations", 500_000)),
        seed=int(config.get("lambda_seed", 2026)),
    )


def run(input_path: Path) -> None:
    name, case, config = _load_case(input_path)
    out_dir = RESULTS / name
    out_dir.mkdir(parents=True, exist_ok=True)

    sim = simulate_company(case)
    lambda_std = _lambda_for(config, case.market, "std")
    lambda_semi = _lambda_for(config, case.market, "semi_std")

    company_std = risk_adjusted_present_value(
        sim.exit_price,
        lambda_risk=lambda_std,
        risk_diversification_factor=case.risk_diversification_factor,
        risk_free_rate=case.market.risk_free_rate,
        years=case.market.years,
        risk_measure="std",
    )
    company_semi = risk_adjusted_present_value(
        sim.exit_price,
        lambda_risk=lambda_semi,
        risk_diversification_factor=case.risk_diversification_factor,
        risk_free_rate=case.market.risk_free_rate,
        years=case.market.years,
        risk_measure="semi_std",
    )

    value_rows = [
        summarize_value_result("company_std", company_std),
        summarize_value_result("company_semi_std", company_semi),
    ]

    for investor in config.get("equation9_investors", []):
        payoff = generic_liquidity_preference_payoff(
            sim.exit_price,
            investment=float(investor["investment"]),
            share=float(investor["share"]),
        )
        value = risk_adjusted_present_value(
            payoff,
            lambda_risk=lambda_semi,
            risk_diversification_factor=case.risk_diversification_factor,
            risk_free_rate=case.market.risk_free_rate,
            years=case.market.years,
            risk_measure="semi_std",
        )
        value_rows.append(summarize_value_result(str(investor["name"]), value))

    pd.DataFrame(value_rows).to_csv(out_dir / "valuation_summary.csv", index=False)

    rights_config = config.get("waterfall_rights", [])
    if rights_config:
        rights = [InvestorRight(**right) for right in rights_config]
        payoffs = allocate_waterfall(sim.exit_price, rights)
        pd.DataFrame(
            [{"payoff_rule": col, **distribution_summary(payoffs[col].to_numpy())} for col in payoffs]
        ).to_csv(out_dir / "waterfall_summary.csv", index=False)

    diagnostics = {
        **distribution_summary(sim.exit_price),
        "zero_exit_probability": sim.zero_exit_probability,
        "terminal_negative_equity_probability": sim.terminal_negative_equity_probability,
        "ever_negative_equity_probability": sim.ever_negative_equity_probability,
        "lambda_std": lambda_std,
        "lambda_semi_std": lambda_semi,
    }
    pd.DataFrame([diagnostics]).to_csv(out_dir / "simulation_diagnostics.csv", index=False)
    sim.terminal_frame().head(int(config.get("terminal_rows_to_save", 10000))).to_csv(
        out_dir / "terminal_simulation_sample.csv",
        index=False,
    )

    summary_lines = [
        f"# {name}",
        "",
        f"- simulations: {case.simulations:,}",
        f"- seed: {case.seed}",
        f"- exit mean: {diagnostics['mean']:.4f}",
        f"- exit std: {diagnostics['std']:.4f}",
        f"- exit lower semi-std: {diagnostics['semi_std']:.4f}",
        f"- company semi-std value: {company_semi.present_value:.4f}",
    ]
    (out_dir / "run_summary.md").write_text("\n".join(summary_lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the PE quant valuation engine from a JSON input file.")
    parser.add_argument("input", type=Path, help="Path to an input JSON file.")
    args = parser.parse_args()
    run(args.input)


if __name__ == "__main__":
    main()
