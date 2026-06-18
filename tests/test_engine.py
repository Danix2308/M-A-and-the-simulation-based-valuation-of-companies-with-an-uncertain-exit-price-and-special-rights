import unittest

import numpy as np

from pe_quant_engine.core import (
    InvestorRight,
    MarketInputs,
    OperatingInputs,
    allocate_waterfall,
    capm_planned_exit_value,
    expected_sales_growth_path,
    generic_liquidity_preference_payoff,
    lower_semi_standard_deviation,
    risk_adjusted_present_value,
    sales_multiple_value,
)


class EngineFormulaTests(unittest.TestCase):
    def test_lower_semi_standard_deviation_uses_mean_shortfalls(self):
        values = np.array([0.0, 2.0, 4.0])
        expected = np.sqrt(((2.0 - 0.0) ** 2 + 0.0 + 0.0) / 3.0)
        self.assertAlmostEqual(lower_semi_standard_deviation(values), expected)

    def test_equation_five_present_value(self):
        cash_flows = np.array([8.0, 10.0, 12.0])
        result = risk_adjusted_present_value(
            cash_flows,
            lambda_risk=0.5,
            risk_diversification_factor=0.5,
            risk_free_rate=0.03,
            years=5,
            risk_measure="std",
        )
        expected = (10.0 - 0.5 * np.std(cash_flows, ddof=0) * 0.5) / (1.03**5)
        self.assertAlmostEqual(result.present_value, expected)

    def test_generic_liquidity_preference_equation_nine(self):
        p = np.array([0.5, 1.0, 3.0])
        payoff = generic_liquidity_preference_payoff(p, investment=1.0, share=0.67)
        np.testing.assert_allclose(payoff, np.array([0.5, 1.0, 2.01]))

    def test_waterfall_conserves_total_exit_price(self):
        p = np.array([0.5, 1.0, 3.0])
        payoffs = allocate_waterfall(
            p,
            [
                InvestorRight("vc", liquidation_preference=1.0, residual_share=0.5),
                InvestorRight("founder", liquidation_preference=0.0, residual_share=0.5),
            ],
        )
        np.testing.assert_allclose(payoffs.sum(axis=1).to_numpy(), p)

    def test_traditional_comparison_formulas(self):
        self.assertAlmostEqual(sales_multiple_value(15.0, 0.7, 6.0), 4.5)
        self.assertAlmostEqual(
            capm_planned_exit_value(
                planned_ebit_t=1.875,
                exit_multiple=8.0,
                debt_0=6.0,
                risk_free_rate=0.03,
                beta=1.8,
                expected_market_return=0.08,
                years=5,
            ),
            2.5,
            places=1,
        )

    def test_expected_sales_growth_path_hits_paper_planned_revenue(self):
        op = OperatingInputs()
        revenue = op.revenue_0
        for growth in expected_sales_growth_path(op, years=5):
            revenue *= 1.0 + growth
        self.assertAlmostEqual(revenue, op.planned_revenue_t, places=8)


if __name__ == "__main__":
    unittest.main()
