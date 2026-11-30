# Learning and practice plan

Budget 20-25 hours/week. Start with one data path and explain it without reading the code.

1. 4 hours: trace one customer from raw monthly input to the as-of feature row. Recompute the three-bill mean by hand; inspect the SQL window definition and source availability timestamp.
2. 4 hours: explain every temporal block and why missing future outcomes are not negatives. Read scikit-learn's calibration and model-evaluation documentation linked in SOURCES.md. Reproduce prevalence, AP and Brier from test_predictions.csv.
3. 4 hours: alter only a training parameter in an isolated copy; compare purged-CV results. Do not use this final test to choose new parameters. Explain why the simpler model was selected and what the bootstrap interval excludes.
4. 4 hours: rebuild one Power BI page from BUILD_GUIDE.md. Explain CALCULATE, KEEPFILTERS, filter direction and the RLS unknown-user test. Verify the actual Desktop output yourself.
5. 4 hours: complete four coding exercises without the solution, then use the supplied expected outputs. Rehearse the 30-second and two-minute pitches and a case where the correct recommendation is not to contact a customer.
6. 2-5 hours: review Privacy Act/IPP3A, Te Mana Raraunga, EA switching guidance and the Algorithm Charter's scope. Write your own deployment checklist and distinguish a retention probability model from an uplift experiment.

The interview bank contains original practice questions grounded in this code and public NZ role requirements. It is not a list of secret employer questions. Model answers are starting points; learn the reasoning and disclose the use of synthetic data and AI assistance.

Free primary resources: [pandas grouping](https://pandas.pydata.org/docs/user_guide/groupby.html) for aggregation; [T-SQL windows](https://learn.microsoft.com/en-us/sql/t-sql/queries/select-over-clause-transact-sql?view=sql-server-ver17) for partitions/order/frames; [scikit-learn evaluation](https://scikit-learn.org/1.7/modules/model_evaluation.html) and [calibration](https://scikit-learn.org/1.7/modules/calibration.html) for probability evidence; [SHAP](https://shap.readthedocs.io/en/latest/generated/shap.LinearExplainer.html) for attribution; [DAX CALCULATE](https://learn.microsoft.com/en-us/dax/calculate-function-dax) and [RLS](https://learn.microsoft.com/en-us/fabric/security/service-admin-row-level-security) for the report. Ethics resources and exact source status are in SOURCES.md. Use the pinned runtime for exercises because current documentation can describe newer versions.
