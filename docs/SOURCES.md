# Sources and attribution

Research/build date: 30/11/2026. Original practice questions, not leaked employer material. Public-source status/limits are preserved in RESEARCH.md.

- [Woolworths NZ Data Scientist, Auckland — Trade Me listing 6228939890](https://www.trademe.co.nz/a/jobs/it/programming-development/auckland/manukau-city/full-time/listing/6228939890): Planning evidence; see RESEARCH.md for exact live/expired/index-only status. Supplementary market file not used in model.

- [University of Auckland careers announcement — LinkedIn](https://nz.linkedin.com/showcase/uoacareers/): Planning evidence; see RESEARCH.md for exact live/expired/index-only status. Supplementary market file not used in model.

- [Halter employer careers page](https://www.halterhq.com/careers): Planning evidence; see RESEARCH.md for exact live/expired/index-only status. Supplementary market file not used in model.

- [NZ Post Data Scientist role description](https://careers.nzpost.co.nz/jobtools/b_fileupload.proc_download?in_file_id=84951777&in_hash_key=95A946A14E421EE76032D838BAAE1126&in_organid=13131&in_servicecode=CUSTOMSEARCH&in_sessionid=0): Planning evidence; see RESEARCH.md for exact live/expired/index-only status. Supplementary market file not used in model.

- [Southern Cross Travel Insurance — SEEK advert 95587855](https://nz.seek.com/job/95587855): Planning evidence; see RESEARCH.md for exact live/expired/index-only status. Supplementary market file not used in model.

- [EA switching trends report](https://www.emi.ea.govt.nz/Retail/Reports/R_SwT_C?_si=v%7C3): Planning evidence; see RESEARCH.md for exact live/expired/index-only status. Supplementary market file not used in model.

- [CSV export](https://www.emi.ea.govt.nz/Retail/Download/DataReport/CSV/R_SwT_C?_rsdr=ALL&_si=v%7C4): Planning evidence; see RESEARCH.md for exact live/expired/index-only status. Supplementary market file not used in model.

- [EA market-structure directory](https://www.emi.ea.govt.nz/Retail/Datasets/MarketStructure): Planning evidence; see RESEARCH.md for exact live/expired/index-only status. Supplementary market file not used in model.

- [20261031_MarketShareTrendsByNetworkReportingRegion.csv](https://www.emi.ea.govt.nz/Retail/Datasets/MarketStructure/20261031_MarketShareTrendsByNetworkReportingRegion.csv): Planning evidence; see RESEARCH.md for exact live/expired/index-only status. Supplementary market file not used in model.

- [EMI legal information](https://www.emi.ea.govt.nz/LegalInformation): Planning evidence; see RESEARCH.md for exact live/expired/index-only status. Supplementary market file not used in model.

- [EA saves and win-backs guidelines](https://www.ea.govt.nz/documents/6010/Saves_and_win-backs_Guidelines.pdf): Planning evidence; see RESEARCH.md for exact live/expired/index-only status. Supplementary market file not used in model.

- [Hays NZ's own recruitment process](https://www.hays.net.nz/join-hays/recruitment-process): Planning evidence; see RESEARCH.md for exact live/expired/index-only status. Supplementary market file not used in model.

- [scikit-learn calibration](https://scikit-learn.org/1.7/modules/calibration.html): Held-out probability calibration; project-specific implementation and results in modelling.py.

- [scikit-learn metrics](https://scikit-learn.org/1.7/modules/model_evaluation.html): Metric definitions, AP and Brier; no claim of employer-required thresholds.

- [SHAP TreeExplainer](https://shap.readthedocs.io/en/latest/generated/shap.TreeExplainer.html): Attribution output/reference semantics; actual champion uses LinearExplainer.

- [SHAP LinearExplainer](https://shap.readthedocs.io/en/latest/generated/shap.LinearExplainer.html): Linear-model explanations used by the selected champion.

- [Privacy Commissioner principles](https://www.privacy.org.nz/privacy-principles/): Current IPP3A context; not a legal compliance certification.

- [Te Mana Raraunga](https://www.temanararaunga.maori.nz/nga-rauemi): Māori data sovereignty resource hub; no inferred authority or ethnicity.

- [Algorithm Charter](https://www.data.govt.nz/toolkit/data-ethics/government-algorithm-transparency-and-accountability/algorithm-charter): Government-agency initiative used as voluntary governance reference.

- [Power BI relationships](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-relationships-understand): Filter paths, star schema and relationship limits.

- [Power BI RLS](https://learn.microsoft.com/en-us/fabric/security/service-admin-row-level-security): Role definition and Viewer access limitations.

- [Power BI projects](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview): PBIP structure; native behaviour still requires user verification.

- [Microsoft Fabric JSON schemas](https://github.com/microsoft/json-schemas/tree/main/fabric): Upstream PBIR schema cache attribution; schema success is not Desktop execution.

- [SQL Server query hints](https://learn.microsoft.com/en-us/sql/t-sql/queries/hints-transact-sql-query?view=sql-server-ver17): Project-only MAXDOP/MAX_GRANT_PERCENT for the observed memory constraint; no server configuration changes.

- [pandas groupby](https://pandas.pydata.org/docs/user_guide/groupby.html): Free split/apply/combine learning reference; delivered code pins pandas 2.2.3 rather than assuming the current documentation version.

- [T-SQL OVER clause](https://learn.microsoft.com/en-us/sql/t-sql/queries/select-over-clause-transact-sql?view=sql-server-ver17): Partitions, ordering and explicit ROWS frames for rolling feature calculations.

- [DAX CALCULATE](https://learn.microsoft.com/en-us/dax/calculate-function-dax): Filter context and KEEPFILTERS for explicit report measures.

EA data: www.emi.ea.govt.nz provided by the Electricity Authority (New Zealand), CC BY 4.0 subject to provider exceptions. The pinned CSV hash and filters are recorded in config/sources.json. No retailer logo or third-party customer dataset is redistributed.
