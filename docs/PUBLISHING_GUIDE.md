# Publishing guide

Suggested repository: `Anchitsood2021/nz-energy-churn-retention`, public publication authorised by the owner on 30/11/2026. Description: "NZ electricity churn and retention portfolio: synthetic customer histories, temporal ML, T-SQL, SHAP and Power BI." Topics: python, sql-server, power-bi, scikit-learn, churn-prediction, new-zealand, responsible-ai, data-science-portfolio.

Review README, licences and native verification first. Capture actual Desktop overview, Auckland targeting, model page and RLS screenshots into reports/screenshots after executing the checklist. Do not label generated matplotlib figures as Power BI screenshots. This package contains no native screenshots because the assistant did not control Desktop.

From this repository, using your own authenticated GitHub account:

After publishing, pin this repository alongside Projects 1 and 2 on your GitHub profile. Keep the recruiter-facing README focused on the decision, measured results, adverse evidence, report screenshots and a short run path. Use small, imperative commits separating data-contract, modelling, report and documentation changes; tag a reviewed delivery release rather than committing generated caches.

```powershell
git init -b main
git config user.name "Anchit"
git config user.email "131604762+Anchitsood2021@users.noreply.github.com"
git add .
git status --short
git commit -m "Build NZ energy churn and retention portfolio"
git remote add origin https://github.com/Anchitsood2021/nz-energy-churn-retention.git
git push -u origin main
```

Create the empty repository on GitHub before the push. Do not add co-author trailers, bot signatures or another person's identity. Upstream data/schema attribution belongs in documentation and is not contributor authorship. Never commit environments, secrets or Desktop caches. This publication includes the model and report CSV inputs; raw data, the DuckDB file and two large feature/staging intermediates are supplied in the release ZIP. Attach the full delivery ZIP, SHA256 and manifest to a release so recruiters can use prebuilt data/model without training. Generated data and models can always be reproduced locally. The owner authorised the public repository linked in README; remote publication evidence is recorded separately.
