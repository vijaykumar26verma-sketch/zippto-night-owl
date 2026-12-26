"""Reproducible analysis of Zippto Night Owl v1.1. Run: python analysis.py."""
from pathlib import Path
from zipfile import ZipFile
import json
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent
LAUNCH = pd.Timestamp('2026-09-28')
END = pd.Timestamp('2026-11-23')  # 56 complete post-launch nights
URL = 'https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip'
CITY = {'bengaluru':'Bengaluru','bangalore':'Bengaluru','blr':'Bengaluru',
        'mumbai':'Mumbai','bombay':'Mumbai','gurugram':'Gurugram','gurgaon':'Gurugram',
        'hyderabad':'Hyderabad','hyd':'Hyderabad'}

def load(zip_path=None):
    path = Path(zip_path or ROOT/'data/dataset.zip')
    if not path.exists():
        from urllib.request import urlretrieve
        path.parent.mkdir(exist_ok=True)
        urlretrieve(URL, path)
    with ZipFile(path) as z:
        read = lambda f: pd.read_csv(z.open(f))
        raw, stores, customers, riders, assignment, rider = [read(f+'.csv') for f in
          ['orders','stores','customers','riders','experiment_assignment','cost_rider_by_hour']]
        cost = json.loads(z.read('cost_sheet.json'))
    return raw, stores, customers, riders, assignment, rider, cost

def prepare():
    raw, stores, customers, riders, assignment, rider, cost = load()
    d = raw.copy()
    utc = d.created_at.str.endswith('Z')
    assert (utc == d.source_system.eq('legacy_pos')).all()
    # Parse the two formats separately: never treat app naive timestamps as UTC.
    d['ts'] = pd.to_datetime(d.created_at.where(~utc), format='%Y-%m-%d %H:%M:%S').fillna(
        pd.to_datetime(d.created_at.where(utc), format='%Y-%m-%dT%H:%M:%SZ') + pd.Timedelta(hours=5,minutes=30))
    assert d.ts.notna().all()
    d['city'] = d.city.str.strip().str.lower().map(CITY)
    assert d.city.notna().all()
    changed_city = raw.city.ne(d.city)
    duplicate = d.duplicated('order_id')
    # Prove same order ID is identical after normalising city and clock.
    canon = d.drop(columns=['created_at','source_system'])
    assert canon.drop_duplicates().order_id.is_unique
    clean = d.drop_duplicates('order_id').copy()
    real = clean.loc[~clean.is_test].copy()
    refunds = real.loc[real.status.eq('REFUNDED')].copy()
    refunds['parent'] = refunds.order_id.str.replace(r'-R$', '', regex=True)
    orders = real.loc[real.status.eq('DELIVERED')].copy()
    assert orders.order_id.is_unique and orders.gmv.gt(0).all()
    assert refunds.gmv.lt(0).all() and refunds.parent.isin(orders.order_id).all()
    refund_map = -refunds.groupby('parent').gmv.sum()
    orders['refund'] = orders.order_id.map(refund_map).fillna(0)
    assert np.isclose(orders.refund.sum(), -refunds.gmv.sum())
    assert orders.refund.le(orders.gmv + .01).all()
    orders['net_gmv'] = orders.gmv - orders.refund
    assert customers.customer_id.is_unique and assignment.customer_id.is_unique
    assert orders.customer_id.isin(customers.customer_id).all()
    orders = orders.merge(assignment[['customer_id','experiment_group']],on='customer_id',how='left',validate='many_to_one')
    assert orders.experiment_group.notna().all()
    assert orders.store_id.isin(stores.store_id).all() and orders.rider_id.isin(riders.rider_id).all()
    assert orders.city.eq(orders.store_id.map(stores.set_index('store_id').city)).all()
    assert orders.delivered_minutes.notna().all()
    orders['hour'] = orders.ts.dt.hour
    orders['date'] = orders.ts.dt.normalize()
    orders['week'] = ((orders.date - pd.Timestamp('2026-08-03')).dt.days // 7 + 1).astype(int)
    orders['band'] = np.where(orders.hour.lt(4),'Night','Day')
    orders['on_time'] = orders.delivered_minutes.le(orders.promised_minutes)
    orders['rider_cost'] = orders.hour.map(rider.set_index('hour').rider_cost_per_order)
    orders['packaging'] = cost['packaging_cost_per_order']
    orders['net_revenue'] = cost['gross_margin_on_goods'] * (orders.gmv - orders.discount) + orders.delivery_fee
    orders['variable_margin'] = orders.net_revenue - orders.rider_cost - orders.packaging
    orders['store_cost'] = 0.0
    post = orders.ts.ge(LAUNCH)
    n = orders.loc[post & orders.band.eq('Night')].copy()
    enabled = stores.loc[stores.night_enabled,['store_id','city']]
    assert n.store_id.isin(enabled.store_id).all()
    ledger = enabled.merge(pd.DataFrame({'date':pd.date_range(LAUNCH,END-pd.Timedelta(days=1))}),how='cross')
    ledger = ledger.merge(n.groupby(['store_id','date']).size().rename('orders').reset_index(),on=['store_id','date'],how='left')
    ledger['orders'] = ledger.orders.fillna(0).astype(int)
    ledger['cost'] = cost['night_store_cost_per_store_per_night_inr']
    ledger['week'] = ((ledger.date-pd.Timestamp('2026-08-03')).dt.days//7+1).astype(int)
    occupied = ledger.loc[ledger.orders.gt(0)].set_index(['store_id','date'])
    per = occupied.cost / occupied.orders
    n['occupied_cost'] = pd.MultiIndex.from_frame(n[['store_id','date']]).map(per)
    # Zero-order store-night has no row to charge. Allocate its costs across
    # night orders of the same city-week, preserving city/week totals and filter additivity.
    empty = ledger.loc[ledger.orders.eq(0)].groupby(['city','week']).cost.sum()
    city_week_orders = n.groupby(['city','week']).size()
    assert empty.index.isin(city_week_orders.index).all()
    per_idle = empty.div(city_week_orders).fillna(0)
    n['idle_cost'] = pd.MultiIndex.from_frame(n[['city','week']]).map(per_idle).fillna(0)
    orders.loc[n.index,'store_cost'] = n.occupied_cost + n.idle_cost
    assert np.isclose(orders.store_cost.sum(),ledger.cost.sum())
    orders['margin'] = orders.variable_margin - orders.store_cost
    # Sensitivity only: refund-adjusted goods revenue, not the cost-sheet base formula.
    orders['margin_refund_adjusted'] = orders.margin - cost['gross_margin_on_goods']*orders.refund
    audit = [
      ('Raw rows',len(raw),'Input'),('Raw exact duplicate rows',int(raw.duplicated().sum()),'Count before standardisation'),
      ('Raw noncanonical city',int(changed_city.sum()),'Trim, lowercase and map aliases'),
      ('Raw UTC rows',int(utc.sum()),'Add 05:30; app already IST'),
      ('Duplicate order IDs removed',int(duplicate.sum()),'Canonical order ID; exact duplicates and cross-source duplicates'),
      ('Rows after deduplication',len(clean),'One row per transaction ID'),
      ('Raw test rows',int(raw.is_test.sum()),'Before deduplication'),
      ('Unique test rows removed',int(clean.is_test.sum()),'Exclude is_test=True'),
      ('Non-test rows',len(real),'After test exclusion'),
      ('Unique cancelled rows excluded',int(real.status.eq('CANCELLED').sum()),'Not delivered'),
      ('Unique refund rows linked',len(refunds),'Strip -R; aggregate negative GMV to delivered parent'),
      ('Clean delivered rows',len(orders),'Final analysis grain'),
      ('Raw missing promo codes',int(raw.promo_code.isna().sum()),'No promo code; preserve missing'),
      ('Raw missing delivery minutes',int(raw.delivered_minutes.isna().sum()),'Refund/cancel rows; no delivered missing'),
      ('Raw discount > GMV',int(raw.discount.gt(raw.gmv).sum()),'Mostly refund/test rows; verify delivered subset'),
      ('Clean delivered discount > GMV',int(orders.discount.gt(orders.gmv).sum()),'Preserve supplied discount; flag economic anomaly'),
      ('Clean duplicate IDs',int(orders.order_id.duplicated().sum()),'Must be zero'),
      ('Unmapped clean city / timestamp',int(orders.city.isna().sum()+orders.ts.isna().sum()),'Must be zero'),
      ('Clean delivered missing delivery minutes',int(orders.delivered_minutes.isna().sum()),'Must be zero'),
      ('Unmatched refund parents',int((~refunds.parent.isin(orders.order_id)).sum()),'Must be zero')]
    return orders, ledger, assignment, customers, pd.DataFrame(audit,columns=['issue','count','fix'])

def units(d, group):
    g=d.groupby(group,observed=True).agg(orders=('order_id','size'),gmv=('gmv','sum'),refunds=('refund','sum'),
        net_gmv=('net_gmv','sum'),discount=('discount','sum'),fee=('delivery_fee','sum'),net_revenue=('net_revenue','sum'),
        rider=('rider_cost','sum'),packaging=('packaging','sum'),store_cost=('store_cost','sum'),
        margin=('margin','sum'),margin_refund_adjusted=('margin_refund_adjusted','sum'),on_time=('on_time','mean'))
    g['aov']=g.gmv/g.orders
    g['margin_per_order']=g.margin/g.orders
    g['refund_adjusted_margin_per_order']=g.margin_refund_adjusted/g.orders
    g['refund_rate_pct']=100*g.refunds/g.gmv
    g['on_time_pct']=100*g.on_time
    return g.reset_index()

def answers(orders, audit, assignment):
    p=orders.loc[orders.ts.ge(LAUNCH)]
    night=p.loc[p.band.eq('Night')]
    b=units(p,'band').set_index('band')
    c=units(night,'city').sort_values('margin_per_order')
    cnt=assignment.groupby('experiment_group').size()
    freq=night.groupby('experiment_group').size()/cnt
    fmt=lambda s: '; '.join(f'{i}: {v:,.2f}' for i,v in s.items())
    a=lambda k:int(audit.set_index('issue').loc[k,'count'])
    rows=[
      (1,f'{len(orders):,}', 'len(orders)'),
      (2,fmt(p.groupby('city').net_gmv.sum().sort_values(ascending=False)), "p.groupby('city').net_gmv.sum().sort_values(ascending=False)"),
      (3,f'{100*len(night)/len(p):.4f}%', '100 * len(night) / len(p)'),
      (4,fmt(b.aov), "units(p,'band').set_index('band').aov"),
      (5,fmt(b.on_time_pct), "100 * p.groupby('band').on_time.mean()"),
      (6,fmt(b.margin_per_order), "p.groupby('band').margin.sum() / p.groupby('band').size()"),
      (7,f"{c.iloc[0].city}: {c.iloc[0].margin_per_order:,.2f}", "units(night,'city').sort_values('margin_per_order').iloc[0]"),
      (8,f"{100*night.groupby('customer_id').size().ge(2).mean():.4f}%", "100 * night.groupby('customer_id').size().ge(2).mean()"),
      (9,fmt(b.refund_rate_pct), "100 * p.groupby('band').refund.sum() / p.groupby('band').gmv.sum()"),
      (10,f"{a('Duplicate order IDs removed'):,}", "audit.set_index('issue').loc['Duplicate order IDs removed','count']"),
      (11,f"{a('Raw UTC rows'):,}", "audit.set_index('issue').loc['Raw UTC rows','count']"),
      (12,f"free_delivery: {freq.free_delivery:.6f}; control: {freq.control:.6f}; lift: {(freq.free_delivery/freq.control-1)*100:.4f}%", "freq = night.groupby('experiment_group').size() / assignment.groupby('experiment_group').size(); (freq.free_delivery/freq.control-1)*100")]
    return pd.DataFrame(rows,columns=['question','answer','query'])

def user_panel(orders, assignment):
    n=orders.loc[orders.ts.ge(LAUNCH)&orders.band.eq('Night')]
    sums=n.groupby('customer_id').agg(n=('order_id','size'),gmv=('gmv','sum'),margin=('margin','sum'),
       variable_margin=('variable_margin','sum'))
    x=assignment[['customer_id','experiment_group']].merge(sums,on='customer_id',how='left').fillna(0)
    x['conversion']=x.n.gt(0).astype(int)
    return x

def compare(x, numerator, denominator=None):
    # Ratio of totals (AOV/margin per order) uses user-cluster delta method;
    # means (including zeros) use independent user-level variance.
    values=[]
    for g in ['control','free_delivery']:
        y=x.loc[x.experiment_group.eq(g)]
        a=y[numerator].to_numpy(float)
        b=y[denominator].to_numpy(float) if denominator else np.ones(len(y))
        if b.mean()==0: return [np.nan]*7
        ratio=a.mean()/b.mean()
        influence=(a-ratio*b)/b.mean()
        values.append((ratio,influence.var(ddof=1)/len(y),len(y)))
    (c,vc,nc),(f,vf,nf)=values
    diff=f-c
    se=np.sqrt(vc+vf)
    df=(vc+vf)**2/(vc**2/(nc-1)+vf**2/(nf-1)) if se else np.inf
    q=stats.t.ppf(.975,df)
    p=2*stats.t.sf(abs(diff/se),df) if se else (1.0 if diff==0 else 0.0)
    return [c,f,diff,diff-q*se,diff+q*se,p,(f/c-1)*100 if c!=0 else np.nan]

def experiment(orders, assignment, customers):
    x=user_panel(orders,assignment)
    metrics=[('Night conversion (fraction)','conversion',None),('Night frequency / assigned user','n',None),
        ('Night AOV (INR)','gmv','n'),('Night margin / order (INR)','margin','n'),
        ('Night margin / assigned user (INR)','margin',None),
        ('Night variable margin / assigned user (INR)','variable_margin',None)]
    cols=['metric','control','free_delivery','difference','ci_low','ci_high','p_value','relative_change_pct']
    result=pd.DataFrame([[m,*compare(x,a,b)] for m,a,b in metrics],columns=cols)
    a=assignment.merge(customers,on='customer_id',validate='one_to_one')
    counts=a.experiment_group.value_counts()
    srm=stats.chisquare(counts).pvalue
    tab=pd.crosstab(a.city,a.experiment_group)
    city_p=stats.chi2_contingency(tab)[1]
    prior=orders.loc[orders.ts.lt(LAUNCH)].groupby('customer_id').size()
    a['pre_orders']=a.customer_id.map(prior).fillna(0)
    a['signup_days']=(LAUNCH-pd.to_datetime(a.signup_date)).dt.days
    balance=pd.DataFrame([['Sample ratio (50/50)',counts.control,counts.free_delivery,srm],
        ['City composition (chi-square)',np.nan,np.nan,city_p],
        ['Pre-launch orders / user',*compare(a,'pre_orders')[:2],compare(a,'pre_orders')[5]],
        ['Account age days',*compare(a,'signup_days')[:2],compare(a,'signup_days')[5]]],columns=['check','control','free_delivery','p_value'])
    weeks=[]
    for w in range(9,17):
        subset=orders.loc[orders.week.eq(w)]
        panel=user_panel(subset,assignment)
        weeks.append([w,*compare(panel,'n')])
    weekly=pd.DataFrame(weeks,columns=['week',*cols[1:]])
    # Compare changes from early (weeks 9-10) to late (15-16) within
    # the same assigned user; a direct interaction-style novelty check.
    early=user_panel(orders.loc[orders.week.isin([9,10])],assignment)
    late=user_panel(orders.loc[orders.week.isin([15,16])],assignment)
    early['late_minus_early']=(late.n-early.n)/2
    novelty=pd.DataFrame([['Weekly frequency: late minus early',*compare(early,'late_minus_early')]],columns=cols)
    n=orders.loc[orders.ts.ge(LAUNCH)&orders.band.eq('Night')]
    fees=n.groupby('experiment_group').delivery_fee.agg(['size','mean','min','max'])
    fees['zero_fee_pct']=100*n.groupby('experiment_group').delivery_fee.apply(lambda s:s.eq(0).mean())
    return result,balance,tab.reset_index(),weekly,novelty,fees.reset_index()

def run():
    o,l,a,c,q=prepare()
    p=o.loc[o.ts.ge(LAUNCH)]
    e,b,city,w,novelty,fees=experiment(o,a,c)
    output=ROOT/'outputs'; output.mkdir(exist_ok=True)
    tables={'data_quality':q,'answers':answers(o,q,a),'unit_economics_band':units(p,'band'),
       'unit_economics_city_band':units(p,['city','band']),'unit_economics_hour_city':units(p,['hour','city']),
       'store_night_ledger':l,'experiment':e,'randomisation':b,'randomisation_city':city,'weekly_experiment':w,'novelty_test':novelty,'experiment_fee_check':fees}
    for name,t in tables.items():t.to_csv(output/(name+'.csv'),index=False)
    print(tables['answers'].to_string(index=False))
    print(e.to_string(index=False)); print(b.to_string(index=False)); print(w.to_string(index=False))
    print('Store-nights:',len(l),'empty:',l.orders.eq(0).sum(),'cost:',l.cost.sum())
    return o,l,a,c,q,tables

if __name__=='__main__': run()
