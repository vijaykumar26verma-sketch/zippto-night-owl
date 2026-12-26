"""Create an executed, reproducible notebook with actual query outputs."""
from pathlib import Path
import nbformat as nbf
import pandas as pd
import contextlib, io, ast
R=Path(__file__).resolve().parent
nb=nbf.v4.new_notebook()
nb.metadata.kernelspec={'display_name':'Python 3','language':'python','name':'python3'}
nb.metadata.language_info={'name':'python','version':'3'}
cells=[]
ns={}
def md(txt): cells.append(nbf.v4.new_markdown_cell(txt))
def code(src):
    cell=nbf.v4.new_code_cell(src)
    tree=ast.parse(src)
    stdout=io.StringIO()
    with contextlib.redirect_stdout(stdout):
        if tree.body and isinstance(tree.body[-1],ast.Expr):
            prefix=ast.Module(body=tree.body[:-1],type_ignores=[])
            exec(compile(prefix,'<cell>','exec'),ns)
            val=eval(compile(ast.Expression(tree.body[-1].value),'<cell>','eval'),ns)
        else:
            exec(compile(tree,'<cell>','exec'),ns);val=None
    outputs=[]
    if stdout.getvalue():outputs.append(nbf.v4.new_output('stream',name='stdout',text=stdout.getvalue()))
    if val is not None:
        data={'text/plain':repr(val)}
        if isinstance(val,pd.DataFrame):data['text/html']=val.to_html(index=True)
        elif isinstance(val,pd.Series):data['text/html']=val.to_frame().to_html(index=True)
        outputs.append(nbf.v4.new_output('execute_result',data=data,execution_count=sum(c.cell_type=='code' for c in cells)+1))
    cell.execution_count=sum(c.cell_type=='code' for c in cells)+1;cell.outputs=outputs
    cells.append(cell)
md('''# Zippto Night Owl | Data Analyst (Gen AI) – Build
**Business question:** Is midnight–4 AM delivery profitable, and does free delivery create incremental demand? 
This notebook uses the supplied v1.1 data and the documented cost formula. **Run all cells from the repository root** with Python 3.11/3.12. Source implementation and validation are in `analysis.py`. The applicant should review, rerun, and explain these results; AI assisted the scaffold and analysis.''')
code("""import pandas as pd
from analysis import load, prepare, units, answers, experiment, LAUNCH
raw, stores, customers_raw, riders, assignment_raw, rider_cost, cost = load()
print('Raw rows:', len(raw))
print('Dataset cost rules:', cost)
raw.head(3)""")
md('## M1: Cleaning audit\nFirst check raw duplicate rows versus repeated transaction IDs. A cross-source duplicate can have a different city spelling or timezone but represent the same order.')
code("""print('Exact duplicate rows:', raw.duplicated().sum())
print('Repeated order IDs:', raw.duplicated('order_id').sum())
example_id = raw.loc[raw.duplicated('order_id', keep=False), 'order_id'].iloc[0]
raw.loc[raw.order_id.eq(example_id), ['order_id','city','created_at','source_system','gmv']]""")
code("""orders, ledger, assignment, customers, audit = prepare()
p = orders.loc[orders.ts.ge(LAUNCH)]
night = p.loc[p.band.eq('Night')]
audit""")
md('The cleaning implementation standardises city spellings, parses legacy UTC and app IST separately, validates that repeated IDs are identical after normalisation, removes tests and cancellations, then attaches each negative refund row to the original delivered order. Night means hour 0–3 in IST.')
code("""print('Reconciliation:', len(raw), 'raw ->', len(orders), 'delivered')
assert orders.order_id.is_unique
assert orders.refund.sum() > 0
print('Store nights:', len(ledger), 'zero orders:', int(ledger.orders.eq(0).sum()))
print('Scheduled cost:', ledger.cost.sum(), 'Allocated cost:', orders.store_cost.sum())
assert abs(ledger.cost.sum()-orders.store_cost.sum()) < 1e-6
ledger.head()""")
md('## M2: Margin build-up\nMargin per order = [0.22 × (GMV − discount) + delivery fee] − rider cost − INR 7 packaging − night store costs. Fixed costs apply to all scheduled nights. Base formula follows cost sheet; refund-adjusted margin is a sensitivity.')
code("units(p,'band').round(3)")
code("units(p,['city','band']).round(3)")
code("units(p,['hour','city']).round(3)")
md('## M3: 12 answers with reproducible queries')
code("answer_table = answers(orders,audit,assignment)\nanswer_table")
questions=['Delivered orders all weeks','Ranked net GMV by city','Night order share (%)','AOV day and night','On-time % day and night','Contribution margin per order','Worst city night margin','Night repeat rate (%)','Refund rate by day/night','Duplicate IDs removed','Raw UTC rows','Free delivery frequency and lift']
for i,row in ns['answer_table'].iterrows():
    md(f"### Q{i+1}. {questions[i]}")
    if i==11:
        code("""freq = night.groupby('experiment_group').size() / assignment.groupby('experiment_group').size()
print(freq)
print('Relative lift %:', 100*(freq.free_delivery/freq.control-1))""")
    else:code(row.query if False else row['query'])
md('## M4: Experiment\nIntent-to-treat includes every assigned user, including zero-order users. Welch tests on user-level outcomes; AOV and margin/order use ratios of totals with user-cluster delta-method intervals. Confidence intervals are 95%, two-sided and unadjusted.')
code('experiment_results, balance, city_balance, weekly, novelty, fees = experiment(orders,assignment,customers)\nbalance')
code('city_balance')
code('fees')
code('experiment_results')
code('weekly')
code('novelty')
md('''### Interpretation
- Night frequency rises 14.85% with free delivery; conversion and AOV differences are statistically inconclusive.
- Contribution per assigned user deteriorates by INR 19.17; variable margin also worsens. Allocated common store costs complicate causal interpretation.
- Randomisation checks: sample ratio, city mix and pre-launch order frequency appear balanced; small account-age difference is significant.
- Direct early-versus-late contrast confirms the early demand lift fades. Week 16 is near zero.
## M5 / M6 / M7
Run `streamlit run app.py` for the filtered dashboard. See `report.pdf` for CFO memo (page 1), answers and interpretation. AI helped generate analysis code, visualisation and the report; the duplicate example demonstrates why an exact-row-only approach is insufficient. Review the source code and run the included test before attesting to your own work.''')
nb.cells=cells
nbf.write(nb,R/'Zippto_Night_Owl.ipynb')
