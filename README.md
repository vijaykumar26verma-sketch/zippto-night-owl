# Zippto Night Owl — Data Analyst (Gen AI) Build

Analysis of the India AI Open supplied Zippto v1.1 dataset. Night delivery launched on 2026-09-28; the question is whether it creates demand at a sustainable contribution margin.

## Key findings

- 316,981 clean delivered orders across 16 weeks, 173,726 since launch.
- Night accounts for 16.89% of post-launch orders. Contribution: -INR 21.52/night order vs +INR 97.17/day order.
- Hyderabad has the lowest night contribution per order (-INR 52.14).
- Free delivery: +14.85% night orders per assigned user, but -INR 19.17 contribution per assigned user (95% CI -20.50 to -17.84). The frequency lift fades by week 16.
- Recommendation: do not expand blanket free delivery; run a targeted paid pilot and evaluate night coverage by city.

## Files

| File | Purpose |
| --- | --- |
| analysis.py | Cleaning, unit economics, answer queries, randomisation and experiment |
| Zippto_Night_Owl.ipynb | Executed notebook with all 12 queries and outputs; run all cells to reproduce |
| app.py | Interactive Streamlit dashboard |
| report.pdf | Full report; CFO memo on page 1 |
| outputs/ | Reproducible CSV tables including the cost ledger |
| test_project.py | Validation and optional dashboard filter smoke tests |
| make_report.py, make_notebook.py | Rebuild report and notebook |
| data/dataset.zip | Original challenge dataset v1.1 (provided by AccioJob) |
| requirements.txt | Python dependencies |
| GUIDE_HINGLISH.md | Review, deployment and interview preparation |

## Run locally

Use Python 3.11 or 3.12. From the repository root:

```bash
python -m pip install -r requirements.txt
python analysis.py
python test_project.py
python -m streamlit run app.py
```

For the notebook: `python -m pip install jupyter ipykernel`, then `jupyter notebook` and open the notebook, choose Run All. Alternatively run the Python analysis above, which uses the identical implementation.

Optional smoke test: `python test_project.py --dashboard`.
Regenerate the notebook and report: `python make_notebook.py`, `python make_report.py`.

If the dataset ZIP is not included, analysis.py downloads the original public challenge link. Data source: https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip

## Deploy on Streamlit Community Cloud

1. Create a **new public** GitHub repo after the brief unlock, e.g. `zippto-night-owl`.
2. Upload this project's contents, not the outer ZIP or enclosing directory. Keep the original folder structure (especially data/ and outputs/), and include app.py, analysis.py, requirements.txt and report.pdf in the repository root.
3. Sign in at https://share.streamlit.io/ using GitHub. Create app, choose the existing repository, branch main, main file path app.py, and deploy. Choose Python 3.11 or 3.12 if the advanced settings offer it.
4. Confirm sharing is public. In an incognito browser verify repo, app URL and report.pdf all open without login. The initial app load may take a little while as it prepares data.
5. Use the actual URLs for submission (never placeholders). Do not submit until you have reviewed and independently reproduced the results.

Official documentation: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy

## Method and limitations

Night is [00:00,04:00) IST and launch is 28 Sep 2026 00:00 IST. Raw UTC strings with Z are converted to IST; naive app times are already IST. Normalise city aliases before deduplicating by transaction ID. Exclude tests and cancellations; link negative refund rows to delivered parent. Net GMV includes refunds; AOV is gross GMV. All 896 planned enabled-store nights are charged, including any zero-order nights (none occur in supplied data). Fixed costs are allocated over the full population before applying dashboard filters.

Base margin follows the explicit cost-sheet formula, 22% × (GMV − discount) + fee − rider − packaging − scheduled night store costs. Refund-adjusted goods margin is a sensitivity, not the base.

Experiment uses assignment, including users with zero orders. User-level Welch and cluster delta-method tests approximate 95% confidence intervals, without multiplicity correction. Common fixed cost allocation introduces dependence; results should be interpreted alongside variable margin per user. A small account-age imbalance is disclosed. The novelty result is supported by a direct early/late user-level contrast.

## AI assistance

AI assisted data inspection, code scaffolding, statistical calculations, dashboard and report. The first exact-duplicate count (1,133) would miss cross-source/spelling representations; the corrected ID count is 3,702. Assertions check canonical equality, dimension joins, linkage and reconciliation; smoke tests verify dashboard filters. Applicant must personally review, rerun and confirm any submission declaration truthfully. No submission or web deployment was performed by the assistant.
