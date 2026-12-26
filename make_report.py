"""Generate the PDF report from reproducible CSV outputs."""
from pathlib import Path
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from xml.sax.saxutils import escape
R=Path(__file__).resolve().parent
def read(name):return pd.read_csv(R/'outputs'/f'{name}.csv')
quality=read('data_quality'); ans=read('answers'); u=read('unit_economics_band').set_index('band'); city=read('unit_economics_city_band'); ex=read('experiment'); bal=read('randomisation'); weekly=read('weekly_experiment'); novelty=read('novelty_test').iloc[0]; fee=read('experiment_fee_check'); ledger=read('store_night_ledger')
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='Kicker',fontName='Helvetica-Bold',fontSize=9,textColor=colors.HexColor('#087F8C'),spaceAfter=9))
styles.add(ParagraphStyle(name='Main',fontName='Helvetica-Bold',fontSize=25,leading=29,textColor=colors.HexColor('#14243b'),spaceAfter=13))
styles.add(ParagraphStyle(name='BodyX',fontName='Helvetica',fontSize=10,leading=15,textColor=colors.HexColor('#22334a'),spaceAfter=8))
styles.add(ParagraphStyle(name='SubX',fontName='Helvetica-Bold',fontSize=13,leading=16,textColor=colors.HexColor('#087F8C'),spaceBefore=12,spaceAfter=7))
styles.add(ParagraphStyle(name='CellX',fontName='Helvetica',fontSize=8.5,leading=11,textColor=colors.HexColor('#22334a')))
styles.add(ParagraphStyle(name='HeadX',fontName='Helvetica-Bold',fontSize=8.5,leading=11,textColor=colors.white))
styles.add(ParagraphStyle(name='CodeX',fontName='Courier',fontSize=8,leading=10,textColor=colors.HexColor('#243b53'),wordWrap='CJK'))
story=[]
def para(s,style='BodyX'): return Paragraph(s,styles[style])
def add(s,style='BodyX'):story.append(para(s,style))
def heading(k,t):add(k,'Kicker');add(t,'Main')
def table(rows,widths,code_col=None):
    vals=[]
    for i,row in enumerate(rows):
        vals.append([para(escape(str(x)), 'HeadX' if i==0 else ('CodeX' if j==code_col else 'CellX')) for j,x in enumerate(row)])
    t=Table(vals,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#17334b')),
        ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#eef4f7')]),('VALIGN',(0,0),(-1,-1),'TOP'),
        ('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),6),
        ('BOTTOMPADDING',(0,0),(-1,-1),6),('LINEBELOW',(0,-1),(-1,-1),.5,colors.HexColor('#bccbd6'))]))
    story.append(t);story.append(Spacer(1,8))
def page():story.append(PageBreak())
def money(x):return f'{x:,.2f}'
def pval(p):return f'{p:.3g}'
def footer(canvas,doc):
    canvas.setFillColor(colors.HexColor('#087F8C'));canvas.rect(0,A4[1]-5*mm,A4[0],5*mm,fill=1,stroke=0)
    canvas.setStrokeColor(colors.HexColor('#d5dfe6'));canvas.line(42,40,A4[0]-42,40)
    canvas.setFillColor(colors.HexColor('#52667c'));canvas.setFont('Helvetica',8)
    canvas.drawString(42,26,'ZIPPTO  /  NIGHT OWL  |  INDIA AI OPEN  |  DATA ANALYST (BUILD)')
    canvas.drawRightString(A4[0]-42,26,f'{doc.page}')
# Page 1: CFO memo
heading('CFO MEMO  /  1 PAGE','Keep a targeted pilot; stop blanket free delivery')
add('Decision window: 28 September – 22 November 2026 • currency: INR • source: Zippto Night Owl v1.1')
add('<b>Recommendation.</b> Do not expand night delivery or keep a universal fee waiver. Restore the night delivery fee in a controlled follow-up experiment; pilot cost or demand improvements in Bengaluru and Mumbai. Review night coverage in Gurugram and Hyderabad. Keep a smaller pilot only if the city can reach a non-negative contribution margin.')
add('Three pieces of evidence','SubX')
table([['Evidence','What it means'],
 ['1. Night margin: -INR 21.52/order; total -INR 631,513.43. Day: +INR 97.17/order.','Night is contribution-negative after all scheduled store costs. Night has INR 48.71/order before night-store overhead.'],
 ['2. City gap: Bengaluru -1.77, Mumbai -9.41, Gurugram -50.65, Hyderabad -52.14 INR/order.','Bengaluru is close to break-even; the other cities need much larger changes.'],
 ['3. Free delivery raises frequency 14.85%, but costs INR 19.17 more margin per assigned user (95% CI -20.50 to -17.84).','The demand uplift is not paying for the fee waiver; week 16 frequency lift is essentially zero.']], [200,310])
add('Risks and next steps','SubX')
add('The 85.72% night repeat rate is descriptive, not proof of incremental habit. Randomisation checks show a small account-age imbalance; week-level results are exploratory. Store costs are shared and the experiment does not prove that removing the waiver would leave demand unchanged. Refund treatment is a financial sensitivity: night margin remains negative at -INR 24.36/order if goods revenue is refund-adjusted.')
add('Track contribution per assigned user as the decision metric in a fresh, pre-registered experiment. Monitor conversion, delivery reliability, refund rate and retention; do not treat eight weeks as a long-term customer lifetime value estimate.')
page()
heading('M1  /  DATA QUALITY','One order. One clock. One city.')
add('Input is the supplied ZIP v1.1, containing 16 weeks of orders (3 Aug–22 Nov, IST), store/customer/rider dimensions, assignment and cost sheet. All analysis uses delivered, non-test orders. Refunds may arrive after the last delivery date and are linked back to the original order.')
table([['Audit check','Rows','Action']]+[[r.issue,f'{r["count"]:,}',r.fix] for _,r in quality.iloc[:12].iterrows()],[195,60,255])
add('<b>Reconciliation:</b> 340,249 − 3,702 duplicate IDs − 900 unique tests − 8,661 cancellations − 10,005 refund rows = 316,981 delivered orders. Refund rows are not dropped economically: their absolute GMV is attached to the parent order.')
add('Exact-row duplication alone detects 1,133 rows; after timestamp/city normalisation, 3,702 repeated IDs are identical in all business fields. UTC marked with Z / legacy_pos gets +05:30; app timestamps are already IST. The night window is [00:00, 04:00).')
add('Other checks: 280,899 raw missing promo codes (no code); 18,921 missing delivered minutes appear on non-delivered rows; 10,299 raw rows have discounts above GMV (none in cleaned delivered data). Zero unmatched refund parents, missing delivered minutes, unmapped city/timestamps, or duplicate IDs remain. All delivered IDs join to dimensions and assignment.')
page()
heading('M2  /  UNIT ECONOMICS','What each order contributes')
add('Cost-sheet base: net revenue = 22% × (GMV − discount) + delivery fee. CM = net revenue − rider cost (by IST hour) − INR 7 packaging − allocated night-store cost. Net GMV = gross GMV − linked refunds. Base margin strictly follows the cost sheet; sensitivity deducts 22% of refunded GMV.')
fields=[('Delivered orders','orders'),('Gross GMV','gmv'),('Refunds','refunds'),('Net GMV','net_gmv'),('Discounts','discount'),('Delivery fee','fee'),('Net revenue','net_revenue'),('Rider cost','rider'),('Packaging','packaging'),('Night store cost','store_cost'),('Contribution margin','margin'),('Margin / order','margin_per_order'),('Refund-adjusted margin / order','refund_adjusted_margin_per_order')]
table([['Metric (INR unless count)','Day','Night']]+[[label, f'{u.loc["Day",key]:,.0f}' if key=='orders' else money(u.loc['Day',key]),f'{u.loc["Night",key]:,.0f}' if key=='orders' else money(u.loc['Night',key])] for label,key in fields],[220,145,145])
add('16 enabled stores × 56 post-launch nights × INR 2,300 = INR 2,060,800. The exhaustive store-night grid has 896 rows, of which 0 have no orders in this version. The code nevertheless includes empty-night costs and pools those in the same city/week if present.')
table([['City','Day CM/order','Night CM/order']]+[[name,money(g.loc[g.band=='Day','margin_per_order'].iloc[0]),money(g.loc[g.band=='Night','margin_per_order'].iloc[0])] for name,g in city.groupby('city')],[200,155,155])
add('Hourly × city build-up is provided in outputs/unit_economics_hour_city.csv; all cost columns remain auditable.')
questions=['Delivered orders after cleaning (all 16 weeks)','Net GMV by city, ranked since launch','Night share since launch','Average order value by band','On-time % by band','Contribution margin per order by band','Most negative night city CM per order','Night repeat rate','Refund rate by band','Duplicate rows removed','Raw UTC-stamped rows','Night orders per assigned user and lift']
for begin,end in [(0,6),(6,12)]:
    page();heading('M3  /  BUSINESS QUESTIONS',f'Answer table {1 if begin==0 else 2} of 2')
    add('Python / pandas queries refer to orders (all delivered), p (post-launch), night (post-launch night), audit and assignment as defined in the notebook. Monetary values in INR.')
    data=[['Business question','Answer','Reproducible query']]
    for i in range(begin,end):
        r=ans.iloc[i];data.append([f'{i+1}. {questions[i]}',r.answer,r.query])
    table(data,[155,180,175],code_col=2)
    if begin==6:
        add('Repeat denominator: unique customers who placed at least one night order, not all assigned customers. Experiment frequency denominator includes every assigned user, even zero-order users. Refund denominator is gross GMV; on-time includes exact promised time.')
    else:
        add('Q6 uses the cost-sheet base formula and total store-night cost. See M2 for the refund-adjusted sensitivity.')
page()
heading('M4  /  EXPERIMENT','Free delivery increases frequency, not profit')
add('Intent-to-treat (ITT): 42,000 assigned users, including users who placed no orders. Compare free_delivery vs control, on delivered night orders from launch. Conversion = at least one delivered night order. Frequency = delivered night orders / all assigned users. AOV and CM/order are ratios of group totals; CM/user includes zero-order users.')
table([['Randomisation check','Control','Free','p-value']]+[[r.check,'—' if pd.isna(r.control) else f'{r.control:,.3f}','—' if pd.isna(r.free_delivery) else f'{r.free_delivery:,.3f}',pval(r.p_value)] for _,r in bal.iterrows()],[220,95,95,100])
add('No evidence of sample ratio mismatch, city mix imbalance or pre-launch order imbalance at 5%. Account age is about 2.95 days lower in treatment (p=0.00885): small but statistically detectable; results are not proof of perfect randomisation. All observed control night orders have INR 25 fee; all treatment night orders have zero fee.')
rows=[['Night metric','Control','Free','Free − control (95% CI)','p-value']]
for _,r in ex.iterrows():
    scale=100 if 'conversion' in r.metric else 1
    label=r.metric.replace('(fraction)','(%)')
    rows.append([label,f'{r.control*scale:.3f}',f'{r.free_delivery*scale:.3f}',f'{r.difference*scale:.3f} [{r.ci_low*scale:.3f}, {r.ci_high*scale:.3f}]',pval(r.p_value)])
table(rows,[150,70,70,155,65])
add('Method: independent user-level Welch inference for means; user-cluster delta-method variance for ratios of totals (AOV, CM/order). All intervals are two-sided 95%, unadjusted for multiple outcomes. Conversion difference is percentage points. Frequency lift is 14.85%. Conversion and AOV are not statistically distinguishable; margin deteriorates substantially.')
add('Allocated fixed costs are shared, so margin CI is approximate and partly accounting allocation. Variable margin/user also worsens (-INR 12.48), supporting the economic conclusion without relying on shared cost allocation.')
page()
heading('M4  /  NOVELTY','The initial frequency lift fades')
table([['Week','Control','Free','Lift %','Difference 95% CI']]+[[int(r.week),f'{r.control:.4f}',f'{r.free_delivery:.4f}',f'{r.relative_change_pct:.2f}',f'[{r.ci_low:.4f}, {r.ci_high:.4f}]'] for _,r in weekly.iterrows()],[65,100,100,85,160])
add(f'Week 9 lift is {weekly.iloc[0].relative_change_pct:.2f}%; week 16 lift is {weekly.iloc[-1].relative_change_pct:.2f}%. The direct within-user late-minus-early test (weeks 15–16 versus weeks 9–10, average per week) gives a treatment-control difference of {novelty.difference:.4f} orders/user/week (95% CI {novelty.ci_low:.4f} to {novelty.ci_high:.4f}; p={pval(novelty.p_value)}). This supports a fading novelty effect; it does not establish the long-term trend.')
add('M5 / Dashboard usage','SubX')
add('The Streamlit app provides seven KPIs: delivered order count, gross and net GMV, gross AOV, margin per order, repeat rate and on-time %. Filter city, day/night, week and experiment group. The city/hour drill-down supports store, week and group breakdowns and downloadable summaries. The experiment tab deliberately keeps the full assigned population; the quality tab includes all 12 answers.')
add('M7 / AI judgment and verification','SubX')
add('AI assistance was used to scaffold Python code, pandas queries, statistical analysis, dashboard and report. A preliminary exact-row duplicate check found 1,133 rows, but treating that as the complete duplicate count would be wrong: after canonicalising city and timezone, 3,702 duplicate IDs are removed. Independent comparisons verify identical business fields, the full row reconciliation, refund linkage and fixed-cost totals. The notebook and tests make results reproducible.')
add('Applicant review required before submission: run the notebook, inspect the duplicate examples, verify the margin formula and reproduce the experiment denominators. This report does not claim the applicant personally completed verification or deployment. Disclose the AI assistance honestly.')
add('Source: India AI Open, Zippto Night Owl dataset v1.1 and supplied challenge brief. No external business figures are used.')
doc=SimpleDocTemplate(str(R/'report.pdf'),pagesize=A4,rightMargin=42,leftMargin=42,topMargin=40,bottomMargin=52)
doc.build(story,onFirstPage=footer,onLaterPages=footer)
