# TextitAI Case Study Run

- scenarios: printed_inputs and moment_matched_to_paper_figures
- printed-input EBIT margin reversion: 0.560256
- matched EBIT margin reversion: 0.500000
- matched EBIT margin sigma multiplier: 2.000000
- valuation lambda std T=5 from paper Table 1: 0.490000
- valuation lambda semi-std T=5 from paper Table 2: 0.600000

## Core Outputs

```text
                       scenario                               metric  engine_value  paper_value                                                                                     note  absolute_error  relative_error_pct
                 printed_inputs                ebit_margin_reversion      0.560256          NaN                    Paper gives mean-reversion equation but not this numeric coefficient.             NaN                 NaN
                 printed_inputs         ebit_margin_sigma_multiplier      1.000000          NaN    1.0 means printed 3%-to-1% margin shock path; other values are moment reconciliation.             NaN                 NaN
                 printed_inputs                      exit_price_mean      8.138483        9.700                                                               Figure 3 and Section IV.2.       -1.561517          -16.098118
                 printed_inputs                       exit_price_std      5.131042        8.200                                                               Figure 3 and Section IV.2.       -3.068958          -37.426314
                 printed_inputs            exit_price_lower_semi_std      3.422932        5.100        Paper says 5.2 earlier and 5.1 later; comparison uses 5.1 from valuation section.       -1.677068          -32.883691
                 printed_inputs                zero_exit_probability      0.063671        0.009 Raw exit price <= 0 before liability clipping; paper calls zero mass insolvency-related.        0.054671          607.460317
                 printed_inputs terminal_negative_equity_probability      0.005086        0.009 Alternative balance-sheet insolvency proxy; PDF does not disclose the exact rating rule.       -0.003914          -43.492063
                 printed_inputs     ever_negative_equity_probability      0.021060        0.009      Alternative pathwise insolvency proxy; PDF does not disclose the exact rating rule.        0.012060          134.000000
                 printed_inputs                    company_value_std      5.935936        6.600                                               Equation (18), using paper Table 1 lambda.       -0.664064          -10.061570
                 printed_inputs               company_value_semi_std      6.134531        7.000                                              Section IV.3.b, using paper Table 2 lambda.       -0.865469          -12.363840
                 printed_inputs     investor_ii_expected_generic_eq9      5.460617        6.500                                                Uses Equation (9) with I=1 and alpha=67%.       -1.039383          -15.990503
                 printed_inputs     investor_ii_semi_std_generic_eq9      2.281778        3.450                                                Uses Equation (9) with I=1 and alpha=67%.       -1.168222          -33.861521
                 printed_inputs        investor_ii_value_generic_eq9      4.119892        4.700                                               Equation (19), using paper Table 2 lambda.       -0.580108          -12.342722
                 printed_inputs investor_i_expected_generic_residual      2.677865        3.200                                                      Residual after Equation (9) payoff.       -0.522135          -16.316712
                 printed_inputs investor_i_semi_std_generic_residual      1.142148        1.750                                                      Residual after Equation (9) payoff.       -0.607852          -34.734378
                 printed_inputs    investor_i_value_generic_residual      2.014382        2.300                                                      Residual after Equation (9) payoff.       -0.285618          -12.418178
moment_matched_to_paper_figures                ebit_margin_reversion      0.500000          NaN                    Paper gives mean-reversion equation but not this numeric coefficient.             NaN                 NaN
moment_matched_to_paper_figures         ebit_margin_sigma_multiplier      2.000000          NaN    1.0 means printed 3%-to-1% margin shock path; other values are moment reconciliation.             NaN                 NaN
moment_matched_to_paper_figures                      exit_price_mean      9.711212        9.700                                                               Figure 3 and Section IV.2.        0.011212            0.115583
moment_matched_to_paper_figures                       exit_price_std      8.009312        8.200                                                               Figure 3 and Section IV.2.       -0.190688           -2.325461
moment_matched_to_paper_figures            exit_price_lower_semi_std      5.095330        5.100        Paper says 5.2 earlier and 5.1 later; comparison uses 5.1 from valuation section.       -0.004670           -0.091568
moment_matched_to_paper_figures                zero_exit_probability      0.164403        0.009 Raw exit price <= 0 before liability clipping; paper calls zero mass insolvency-related.        0.155403         1726.698413
moment_matched_to_paper_figures terminal_negative_equity_probability      0.064414        0.009 Alternative balance-sheet insolvency proxy; PDF does not disclose the exact rating rule.        0.055414          615.714286
moment_matched_to_paper_figures     ever_negative_equity_probability      0.150051        0.009      Alternative pathwise insolvency proxy; PDF does not disclose the exact rating rule.        0.141051         1567.238095
moment_matched_to_paper_figures                    company_value_std      6.684295        6.600                                               Equation (18), using paper Table 1 lambda.        0.084295            1.277199
moment_matched_to_paper_figures               company_value_semi_std      7.058393        7.000                                              Section IV.3.b, using paper Table 2 lambda.        0.058393            0.834192
moment_matched_to_paper_figures     investor_ii_expected_generic_eq9      6.513907        6.500                                                Uses Equation (9) with I=1 and alpha=67%.        0.013907            0.213946
moment_matched_to_paper_figures     investor_ii_semi_std_generic_eq9      3.405989        3.450                                                Uses Equation (9) with I=1 and alpha=67%.       -0.044011           -1.275673
moment_matched_to_paper_figures        investor_ii_value_generic_eq9      4.737542        4.700                                               Equation (19), using paper Table 2 lambda.        0.037542            0.798768
moment_matched_to_paper_figures investor_i_expected_generic_residual      3.197305        3.200                                                      Residual after Equation (9) payoff.       -0.002695           -0.084217
moment_matched_to_paper_figures investor_i_semi_std_generic_residual      1.689999        1.750                                                      Residual after Equation (9) payoff.       -0.060001           -3.428642
moment_matched_to_paper_figures    investor_i_value_generic_residual      2.320681        2.300                                                      Residual after Equation (9) payoff.        0.020681            0.899178
```

## Traditional Comparison

```text
               method    value  paper_value  absolute_error
   sales_multiple_va1 4.500000          4.5        0.000000
capm_planned_exit_va2 2.511403          2.5        0.011403
```