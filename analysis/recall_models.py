"""H1 robustness check: does adding story and order change the condition effect on total recall?

    python -m analysis.recall_models --table results/anon_scores.csv

Runs on the anonymised table, so anyone can reproduce it from the repo.
total ~ condition + story + order + (1|participant), and the same model with participant
fixed effects (t test, df = 21), which is the small-sample version of the same comparison.
"""
import argparse

import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

FIXED = 'recall_total_0_12 ~ C(condition, Treatment("static")) + C(story) + C(order)'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--table", default="results/anon_scores.csv")
    args = parser.parse_args()
    df = pd.read_csv(args.table)

    wide = df.pivot(index="participant", columns="condition", values="recall_total_0_12")
    w = stats.wilcoxon(wide.gesture, wide.static)
    print(f"Wilcoxon (planned H1): W={w.statistic:.0f}, p={w.pvalue:.3f}")

    mixed = smf.mixedlm(FIXED, df, groups=df.participant).fit(reml=True)
    print(mixed.summary())

    ols = smf.ols(FIXED + " + C(participant)", df).fit()
    terms = [t for t in ols.params.index if not t.startswith("C(participant)") and t != "Intercept"]
    print(f"Participant fixed effects, t test (df={ols.df_resid:.0f}):")
    print(pd.DataFrame({"b": ols.params[terms], "p": ols.pvalues[terms],
                        "ci_low": ols.conf_int().loc[terms, 0],
                        "ci_high": ols.conf_int().loc[terms, 1]}).round(3).to_string())


if __name__ == "__main__":
    main()
