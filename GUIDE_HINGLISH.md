# Vijay — quick verification and deployment guide

## 1. Project samjho (10–20 min)

- GMV = customer ke order ka gross amount. Net GMV = GMV minus refund.
- AOV = GMV / total delivered orders. Ye gross basis par hai.
- Contribution margin = 22% × (GMV − discount) + delivery fee − rider cost − packaging − store cost.
- Night store cost: 16 stores × 56 nights × INR 2,300 = INR 20,60,800.
- Day CM/order +97.17; Night CM/order −21.52. Night profitable nahi hai.
- Night repeat rate 85.72% hai. Isse habit ka proof nahi milta, sirf repeat activity dikh rahi hai.
- Treatment group 21,098 users; control 20,902 users. Zero orders wale users bhi denominator mein hain.
- Free delivery frequency 0.746706 vs control 0.650129; lift 14.85%. Lekin margin per user INR 19.17 kam. Week 16 mein lift lagbhag zero.

## 2. Khud verify karo

Windows PowerShell/Terminal mein extracted project folder kholo. Python 3.11 available ho to:
```powershell
python -m pip install -r requirements.txt
python analysis.py
python test_project.py
python -m streamlit run app.py
```
Browser mein dashboard open hoga. Night filter lagao: 29,343 orders. Night + Bengaluru: 10,070 orders. All filters reset: 173,726. In results ko CSV/report se compare karo. Notebook run karna ho:
```powershell
python -m pip install jupyter ipykernel
jupyter notebook
```
Zippto_Night_Owl.ipynb kholkar Run All. Source code analysis.py mein hai, har query notebook mein hai.

## 3. GitHub upload

https://github.com/new par sign in → Repository name: zippto-night-owl → Public → Create repository. Upload files option se extracted folder ke andar ki files and data/ outputs/ folders drag karo; ZIP ko as a whole upload nahi karna. Commit changes. Confirm app.py, requirements.txt, analysis.py, report.pdf aur notebook root level par visible hain.

## 4. Live dashboard deployment

https://share.streamlit.io/ par GitHub se login → Create app → already have an app → repo select karo → Branch main → Main file path app.py → Deploy. App ka actual .streamlit.app link copy karo. Public access check karna hai. Dashboard initially load hone mein thoda time lega.

## 5. Submission se pehle

Incognito mein public repository, dashboard and report.pdf GitHub file URL jaanch lo. Submission form mein teeno actual links do. Form links lock ho jaate hain. Main ne tumhari taraf se submit nahi kiya hai.

## 6. Walkthrough practice — apni language mein samjho

Q: How did you clean the data?
A: I converted UTC timestamps to IST, standardised city names, removed duplicate order IDs and test orders, excluded cancellations, and linked refunds to original delivered orders.

Q: Why did you not remove only exact duplicates?
A: The same order can have different city spellings and time formats. The exact duplicate check showed 1,133 rows, but standardisation and order ID validation identified 3,702 repeated rows.

Q: How did you calculate contribution margin?
A: I used the cost sheet. Net revenue is 22 percent of GMV minus discount, plus delivery fee. I subtracted rider cost, packaging and night store cost. I included every scheduled store-night.

Q: Why not just divide by customers who ordered?
A: The experiment was assigned to all users. Users with zero orders must be included to measure the effect of assignment fairly.

Q: Is free delivery successful?
A: It increased night orders per assigned user by around 14.85 percent, but reduced contribution margin per user. The initial uplift faded over the weeks.

Q: Could the result be wrong?
A: The account-age balance was slightly different between groups, and shared store costs make margin uncertainty approximate. The experiment covers only eight weeks, so we cannot prove long-term habit. Conversion and AOV changes are not statistically clear.

Q: How did you use AI?
A: Be honest. AI helped create the code and analysis. Explain what you personally reran, verified and learned; do not claim independent work you did not perform.

## Submission description (adapt after personally verifying)

If you have actually reviewed and reproduced the analysis, describe the project honestly in 3 lines: 
- AI-assisted analysis of 16 weeks of grocery orders, with data cleaning and 12 reproducible business-metric queries.
- Day/night contribution margin and free-delivery experiment analysis, including confidence intervals and weekly demand trends.
- Streamlit dashboard, a CFO recommendation and a documented validation workflow.

The form's independent-work declaration is consequential. Do not tick it unless you can truthfully confirm that your work meets the competition's rules for AI-assisted analysis. If unsure, ask AccioJob before submitting.
