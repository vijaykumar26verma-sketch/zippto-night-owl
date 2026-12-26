"""Run: python test_project.py; optional dashboard smoke: python test_project.py --dashboard."""
import sys
import numpy as np
from analysis import prepare,answers,units,experiment,LAUNCH
o,l,a,c,q=prepare()
p=o[o.ts.ge(LAUNCH)]
n=p[p.band.eq('Night')]
assert len(o)==316981
assert len(n)==29343 and len(p)==173726
assert len(l)==896 and np.isclose(l.cost.sum(),2060800)
assert np.isclose(n.store_cost.sum(),l.cost.sum())
assert np.isclose(p.margin.sum(),p.net_revenue.sum()-p.rider_cost.sum()-p.packaging.sum()-l.cost.sum())
assert len(answers(o,q,a))==12
e,b,city,w,novelty,fees=experiment(o,a,c)
assert len(a)==42000 and len(w)==8
assert np.isclose(e.iloc[1].free_delivery,n[n.experiment_group.eq('free_delivery')].shape[0]/21098)
assert e.iloc[1].ci_low>0 and e.iloc[4].ci_high<0
assert (novelty.ci_high<0).all()
print("PASS: row counts, cost reconciliation, metric checks, experiment and novelty")
if '--dashboard' in sys.argv:
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file('app.py',default_timeout=120).run()
    assert not app.exception, app.exception
    assert app.metric[0].value=='173,726',app.metric[0].value
    app.sidebar.multiselect[1].set_value(['Night']).run(timeout=120)
    assert not app.exception, app.exception
    assert app.metric[0].value=='29,343',app.metric[0].value
    app.sidebar.multiselect[0].set_value(['Bengaluru']).run(timeout=120)
    assert not app.exception,app.exception
    assert app.metric[0].value=='10,070',app.metric[0].value
    app.sidebar.multiselect[0].set_value([]).run(timeout=120)
    assert not app.exception,app.exception
    print("PASS: dashboard launch, Night filter, City filter, empty selection")
