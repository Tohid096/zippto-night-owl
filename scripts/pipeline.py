#!/usr/bin/env python3
"""
Zippto Night Owl — master analysis pipeline.
Reads raw CSVs from data/, produces:
  work/clean_orders.parquet   cleaned orders with IST timestamps, refunds attached
  work/cube.parquet           dashboard cube (city x band x week x group)
  work/metrics.json           every number used in report/memo/dashboard
Covers M1-M4 + bonus.
"""
import json, os
import numpy as np
import pandas as pd
from scipy import stats

BASE = '/home/z/my-project'
D = lambda p: os.path.join(BASE, p)
LAUNCH = pd.Timestamp('2026-09-28 00:00:00')
GM = 0.22                      # gross margin on goods
PACK = 7.0                     # packaging per order
NIGHT_STORE_COST = 2300.0      # per night-enabled store per night
RIDER_COST = {0:58.,1:58.,2:58.,3:58.,4:42.,5:42.,22:42.,23:42.}  # default 34

def rider_cost(h): return RIDER_COST.get(int(h), 34.0)

# ---------------------------------------------------------------- load raw
o = pd.read_csv(D('data/orders.csv'))
stores = pd.read_csv(D('data/stores.csv'))
customers = pd.read_csv(D('data/customers.csv'))
exp = pd.read_csv(D('data/experiment_assignment.csv'))

M = {}  # metrics registry

# ---------------------------------------------------------------- M1 cleaning
raw_rows = len(o)
o['created_at'] = o['created_at'].astype(str)

# 1) test orders
test_rows = o[o.is_test]
n_test = len(test_rows)
ntest_customer_prefixes = sorted(test_rows.customer_id.unique().tolist())[:3]
nt = o[~o.is_test].copy()

# 2) city spellings
CITY_MAP = {
    'bengaluru':'Bengaluru','bangalore':'Bengaluru','blr':'Bengaluru',
    'mumbai':'Mumbai','bombay':'Mumbai',
    'gurugram':'Gurugram','gurgaon':'Gurugram',
    'hyderabad':'Hyderabad','hyd':'Hyderabad',
}
city_raw_counts = o.city.value_counts().to_dict()
nt['city_std'] = nt.city.str.strip().str.lower().map(CITY_MAP)
assert nt.city_std.isna().sum() == 0
n_city_fixed = int((nt.city.str.strip() != nt.city_std).sum())

# 3) duplicates
dup_ids_involved = int(nt.duplicated(subset='order_id', keep=False).sum())
full_dup_rows = int(nt.duplicated().sum())
n_dup_removed = int(nt.duplicated(subset='order_id').sum())
clean = nt.drop_duplicates(subset='order_id', keep='first').copy()
n_unique = len(clean)

# 4) timestamps: app rows are IST naive; legacy_pos rows are UTC ("Z")
utc_rows = int((o.source_system == 'legacy_pos').sum())
z_rows = int(o.created_at.str.endswith('Z').sum())
ts = pd.to_datetime(o.created_at.str.replace('Z','',regex=False), format='mixed', errors='coerce')
o['ts_naive'] = ts
o['ts_ist'] = np.where(o.source_system=='legacy_pos', ts + pd.Timedelta(hours=5, minutes=30), ts)
o['is_utc'] = o.source_system.eq('legacy_pos')
# duplicates that exist BECAUSE of dual-source logging
dual_pairs = int(o[o.duplicated(subset='order_id', keep=False)]
                 .groupby('order_id').source_system
                 .apply(lambda s: set(s) == {'app','legacy_pos'}).sum())

clean['ts_naive'] = pd.to_datetime(clean.created_at.str.replace('Z','',regex=False), format='mixed', errors='coerce')
clean['created_ist'] = np.where(clean.source_system=='legacy_pos',
                                clean.ts_naive + pd.Timedelta(hours=5, minutes=30),
                                clean.ts_naive)
clean['hour'] = clean.created_ist.dt.hour
clean['date'] = clean.created_ist.dt.date
clean['week'] = ((clean.created_ist - pd.Timestamp('2026-08-03')).dt.days // 7) + 1
clean['band'] = np.where(clean.hour < 4, 'night', 'day')
clean['since_launch'] = clean.created_ist >= LAUNCH

# 5) refunds: separate negative rows, link by order_id ('-R' suffix)
refunds_all = clean[clean.status == 'REFUNDED'].copy()
refunds_all['base_id'] = refunds_all.order_id.str.replace('-R','',regex=False)
base = clean[clean.status != 'REFUNDED'].set_index('order_id')
refunds_all['base_created'] = refunds_all.base_id.map(base.created_ist)
refunds_all['base_hour'] = refunds_all.base_created.dt.hour
refunds_all['base_status'] = refunds_all.base_id.map(base.status)
lag_hours = ((refunds_all.created_ist - refunds_all.base_created).dt.total_seconds()/3600)
refund_rows_total = len(refunds_all)
refund_base_missing = int(refunds_all.base_created.isna().sum())
refund_base_delivered = int((refunds_all.base_status=='DELIVERED').sum())
prelaunch_night_rows = int(((~refunds_all.base_created.isna()) &
                            (refunds_all.base_created < LAUNCH) &
                            (refunds_all.base_hour < 4)).sum())
# NOTE pre-launch "night" rows are refund artifacts — the base orders were placed in day
# evening (19:30-22:30) and refunded 6h later. Zero true night orders existed before launch.

dlv = clean[clean.status == 'DELIVERED'].copy()

# attach refunds to delivered base orders (all refunds link to DELIVERED bases)
refunds = refunds_all[refunds_all.base_status=='DELIVERED'].copy()
refunds['refunded_gmv'] = -refunds.gmv
ref_attach = refunds.groupby('base_id').agg(refunded_gmv=('refunded_gmv','sum'))
dlv = dlv.merge(ref_attach, left_on='order_id', right_index=True, how='left')
dlv['refunded_gmv'] = dlv.refunded_gmv.fillna(0.0)

# final delivered dataset
M['q1_delivered_total'] = int(len(dlv))
M['clean_unique_orders'] = int(n_unique)
M['raw_rows'] = int(raw_rows)
M['test_rows'] = int(n_test)
M['dup_rows_removed'] = int(n_dup_removed)
M['dup_ids_involved'] = int(dup_ids_involved)
M['full_dup_rows'] = int(full_dup_rows)
M['dual_source_pairs'] = int(dual_pairs)
M['utc_rows_raw'] = int(utc_rows)
M['z_rows_raw'] = int(z_rows)
M['city_raw_counts'] = city_raw_counts
M['n_city_fixed'] = int(n_city_fixed)
M['refund_rows_total'] = int(refund_rows_total)
M['refund_base_missing'] = refund_base_missing
M['refund_base_delivered'] = refund_base_delivered
M['refund_lag_hours_mean'] = float(lag_hours.mean())
M['prelaunch_night_refund_artifacts'] = prelaunch_night_rows

# ---------------------------------------------------------------- M2/M3 core analytics
sl = dlv[dlv.since_launch].copy()   # delivered since launch
M['dlv_since_launch'] = int(len(sl))

def city_net_gmv(df):
    g = df.groupby('city_std').apply(
        lambda x: x.gmv.sum() - x.refunded_gmv.sum(), include_groups=False)
    return g.sort_values(ascending=False)

net_gmv = city_net_gmv(sl)
M['q2_net_gmv_by_city'] = {k: round(float(v),2) for k,v in net_gmv.items()}
M['q2_rank'] = list(net_gmv.index)

M['q3_night_share_pct'] = round(100*(sl.band=='night').mean(), 2)
M['q3_night_orders'] = int((sl.band=='night').sum())
M['q3_day_orders'] = int((sl.band=='day').sum())

M['q4_aov_night'] = round(float(sl[sl.band=='night'].gmv.mean()), 2)
M['q4_aov_day'] = round(float(sl[sl.band=='day'].gmv.mean()), 2)

sl['on_time'] = sl.delivered_minutes <= sl.promised_minutes
M['q5_ontime_night_pct'] = round(100*float(sl[sl.band=='night'].on_time.mean()), 2)
M['q5_ontime_day_pct'] = round(100*float(sl[sl.band=='day'].on_time.mean()), 2)

# ---- margin build-up ----
dlv['rider_cost'] = dlv.hour.map(rider_cost)
dlv['net_revenue'] = GM*(dlv.gmv - dlv.discount) + dlv.delivery_fee
dlv['gross_margin'] = GM*(dlv.gmv - dlv.discount)
dlv['net_rev_after_refund'] = dlv.net_revenue - GM*dlv.refunded_gmv
sl = dlv[dlv.since_launch].copy()

# night store cost: spread per store-night, INCLUDING empty store-nights
night_dates = pd.date_range('2026-09-28', '2026-11-22').date   # nights with any orders
ne_stores = stores[stores.night_enabled].store_id.tolist()
store_nights = pd.MultiIndex.from_product([ne_stores, night_dates], names=['store_id','date']).to_frame(index=False)
sn_orders = (sl[sl.band=='night'].groupby(['store_id','date']).size()
             .rename('n_orders').reset_index())
store_nights = store_nights.merge(sn_orders, on=['store_id','date'], how='left')
store_nights['n_orders'] = store_nights.n_orders.fillna(0).astype(int)
M['store_nights_total'] = int(len(store_nights))
M['store_nights_empty'] = int((store_nights.n_orders==0).sum())
M['store_nights_total_cost'] = float(NIGHT_STORE_COST*len(store_nights))
M['avg_orders_per_store_night'] = round(float(store_nights.n_orders.mean()),1)
M['night_store_cost_per_order'] = round(float(NIGHT_STORE_COST*len(store_nights)/ (sl.band=='night').sum()),2)

sl = sl.merge(store_nights, on=['store_id','date'], how='left')
sl['store_cost_alloc'] = np.where(sl.band=='night',
                                  NIGHT_STORE_COST/sl.n_orders, 0.0)
sl['contribution'] = (sl.net_rev_after_refund - sl.rider_cost
                      - PACK - sl.store_cost_alloc)

def margin_stats(df):
    n = len(df)
    if n == 0: return {}
    return {
        'orders': int(n),
        'gmv': round(float(df.gmv.sum()),0),
        'net_revenue': round(float(df.net_rev_after_refund.sum()),0),
        'rider_cost': round(float(df.rider_cost.sum()),0),
        'packaging_cost': round(float(PACK*n),0),
        'store_cost': round(float(df.store_cost_alloc.sum()),0),
        'cm_total': round(float(df.contribution.sum()),0),
        'cm_per_order': round(float(df.contribution.mean()),2),
    }
M['margin_by_band'] = {b: margin_stats(sl[sl.band==b]) for b in ['night','day']}
M['margin_by_city_band'] = {f'{c}|{b}': margin_stats(sl[(sl.city_std==c)&(sl.band==b)])
                            for c in sorted(sl.city_std.unique()) for b in ['night','day']}

# Q7: worst city by CM per night order
night_city_cm = {c: v['cm_per_order'] for c,v in
                 {k.split('|')[0]: v for k,v in M['margin_by_city_band'].items() if k.endswith('|night')}.items()}
worst_city = min(night_city_cm, key=night_city_cm.get)
M['q7_worst_city'] = worst_city
M['q7_city_cm_night'] = {k: round(v,2) for k,v in night_city_cm.items()}

# Q8 repeat rate
night_cust = sl[sl.band=='night'].groupby('customer_id').size()
M['q8_night_customers'] = int(len(night_cust))
M['q8_repeat_pct'] = round(100*float((night_cust>=2).mean()), 2)
# day repeat for comparison
day_cust = sl[sl.band=='day'].groupby('customer_id').size()
M['day_customers'] = int(len(day_cust))
M['day_repeat_pct'] = round(100*float((day_cust>=2).mean()), 2)

# Q9 refund rates (refunded GMV as % of GMV, night vs day)
def refund_rate(df):
    g = df.gmv.sum(); r = df.refunded_gmv.sum()
    return round(100*float(r/g), 2)
M['q9_refund_rate_night'] = refund_rate(sl[sl.band=='night'])
M['q9_refund_rate_day'] = refund_rate(sl[sl.band=='day'])
M['q9_refunded_gmv_night'] = round(float(sl[sl.band=='night'].refunded_gmv.sum()),0)
M['q9_refunded_gmv_day'] = round(float(sl[sl.band=='day'].refunded_gmv.sum()),0)

# ---------------------------------------------------------------- M4 experiment
ex = exp.rename(columns={'experiment_group':'group'})
slx = sl.merge(ex[['customer_id','group']], on='customer_id', how='left')
dlvx = dlv[dlv.since_launch].merge(ex[['customer_id','group']], on='customer_id', how='left')

# Q12: night orders per assigned user
night_by_grp = slx[slx.band=='night'].groupby('group').size()
users_by_grp = ex.groupby('group').size()
q12 = (night_by_grp / users_by_grp)
M['q12_night_orders_per_user'] = {k: round(float(v),4) for k,v in q12.items()}
M['q12_lift_pct'] = round(100*float(q12['free_delivery']/q12['control']-1), 2)

# randomisation checks
assigned = ex.merge(customers, on='customer_id')
rand_city = pd.crosstab(assigned.city, assigned.group)
chi2, p_city, _, _ = stats.chi2_contingency(rand_city)
M['rand_city_chi2'] = round(float(chi2),3); M['rand_city_p'] = round(float(p_city),4)
M['rand_share'] = {g: round(float(v/len(assigned)),4) for g,v in assigned.group.value_counts().items()}

pre = dlv[~dlv.since_launch].merge(ex[['customer_id','group']], on='customer_id', how='left')
pre_per_user = pre.groupby(['customer_id','group']).size().reset_index(name='n')
t_pre = pre_per_user[pre_per_user.group=='free_delivery'].n
c_pre = pre_per_user[pre_per_user.group=='control'].n
tstat, p_pre = stats.ttest_ind(t_pre, c_pre, equal_var=False)
M['rand_pre_orders_mean'] = {'free_delivery': round(float(t_pre.mean()),3), 'control': round(float(c_pre.mean()),3)}
M['rand_pre_orders_p'] = round(float(p_pre),4)
M['rand_pre_aov'] = {'free_delivery': round(float(pre[pre.group=='free_delivery'].gmv.mean()),2),
                     'control': round(float(pre[pre.group=='control'].gmv.mean()),2)}

# conversion: % of assigned users with >=1 delivered order since launch (any band)
conv = dlvx.groupby('group').customer_id.nunique() / users_by_grp
M['exp_conversion'] = {k: round(float(v),4) for k,v in conv.items()}
# night conversion
nconv = slx[slx.band=='night'].groupby('group').customer_id.nunique() / users_by_grp
M['exp_night_conversion'] = {k: round(float(v),4) for k,v in nconv.items()}
# night conversion z-test
nt_users = slx[slx.band=='night'].groupby('group').customer_id.nunique()
p1, p2 = nconv['free_delivery'], nconv['control']
pp = (nt_users.sum())/(users_by_grp.sum())
se = np.sqrt(pp*(1-pp)*(1/users_by_grp['free_delivery']+1/users_by_grp['control']))
z = (p1-p2)/se
M['exp_night_conv_lift_pct'] = round(100*float(p1/p2-1),1)
M['exp_night_conv_z'] = round(float(z),2)
M['exp_night_conv_p'] = round(float(2*(1-stats.norm.cdf(abs(z)))),4)

# frequency: night orders per active night user
freq = slx[slx.band=='night'].groupby(['group','customer_id']).size().reset_index(name='n')
M['exp_freq_per_night_user'] = {g: round(float(df.n.mean()),3) for g,df in freq.groupby('group')}
tf, cf = freq[freq.group=='free_delivery'].n, freq[freq.group=='control'].n
tstat_f, p_f = stats.ttest_ind(tf, cf, equal_var=False)
M['exp_freq_p'] = round(float(p_f),4)
# AOV night
M['exp_night_aov'] = {g: round(float(df.gmv.mean()),2) for g,df in slx[slx.band=='night'].groupby('group')}
ta, ca = slx[(slx.band=='night')&(slx.group=='free_delivery')].gmv, slx[(slx.band=='night')&(slx.group=='control')].gmv
tstat_a, p_a = stats.ttest_ind(ta, ca, equal_var=False)
M['exp_aov_p'] = round(float(p_a),4)
# CM per night order by group (store cost spread within group)
cmg = {g: round(float(df.contribution.mean()),2) for g,df in slx[slx.band=='night'].groupby('group')}
M['exp_night_cm'] = cmg
tc, cc = slx[(slx.band=='night')&(slx.group=='free_delivery')].contribution, slx[(slx.band=='night')&(slx.group=='control')].contribution
tstat_c, p_c = stats.ttest_ind(tc, cc, equal_var=False)
M['exp_cm_p'] = round(float(p_c),4)
M['exp_cm_diff'] = round(float(tc.mean()-cc.mean()),2)

# Q12 Poisson CIs
def pois_ci(k, alpha=0.05):
    lo = 0.5*stats.chi2.ppf(alpha/2, 2*k) if k>0 else 0
    hi = 0.5*stats.chi2.ppf(1-alpha/2, 2*(k+1))
    return lo, hi
for g in ['free_delivery','control']:
    k = int(night_by_grp[g]); n = int(users_by_grp[g])
    lo, hi = pois_ci(k)
    M[f'q12_ci_{g}'] = [round(lo/n,4), round(hi/n,4)]

# delivery fee check
M['exp_fee_check'] = {f'{g}|{b}': round(float(slx[(slx.group==g)&(slx.band==b)].delivery_fee.mean()),2)
                      for g in ['free_delivery','control'] for b in ['night','day']}

# novelty effect: weekly night orders per user by group + weekly diff
wk = slx[slx.band=='night'].groupby(['week','group']).agg(
    orders=('order_id','size'), users=('customer_id','nunique')).reset_index()
wk['per_user'] = wk.orders / wk.group.map(users_by_grp)
M['novelty_weekly'] = {int(r.week): {r.group: round(float(r.per_user),4)} for _,r in wk.iterrows()}
wk_pivot = wk.pivot(index='week', columns='group', values='per_user')
wk_pivot['diff'] = wk_pivot['free_delivery'] - wk_pivot['control']
wk_pivot['ratio'] = wk_pivot['free_delivery']/wk_pivot['control']
M['novelty_weekly_table'] = {int(w): {'fd': round(float(r['free_delivery']),4),
                                      'ct': round(float(r['control']),4),
                                      'lift_pct': round(100*float(r['ratio']-1),1)}
                             for w, r in wk_pivot.iterrows()}
first4 = wk_pivot.loc[wk_pivot.index<=12]  # launch week=9; weeks 9-12
last4 = wk_pivot.loc[wk_pivot.index>=13]
M['novelty_first4_lift'] = round(100*float(first4['free_delivery'].mean()/first4['control'].mean()-1),1)
M['novelty_last4_lift'] = round(100*float(last4['free_delivery'].mean()/last4['control'].mean()-1),1)

# night orders on non-enabled stores (spillover / leakage) — ALL statuses
ne_all = clean[(clean.since_launch) & (clean.hour<4) & (~clean.store_id.isin(ne_stores))]
M['night_non_enabled_orders'] = int(len(ne_all))
M['night_non_enabled_by_city'] = ne_all.city_std.value_counts().to_dict()
M['night_non_enabled_by_status'] = ne_all.status.value_counts().to_dict()

# promo mix + discount depth on night orders by group
_night_orders = slx[slx.band=='night'].copy()
_night_orders['promo_code'] = _night_orders.promo_code.fillna('none')
pm = _night_orders.groupby(['group','promo_code']).size().unstack(fill_value=0)
M['night_promo_by_group'] = {g: {c: int(pm.loc[g,c]) for c in pm.columns} for g in pm.index}
M['night_discount_by_group'] = {g: round(float(df.discount.mean()),2) for g,df in slx[slx.band=='night'].groupby('group')}
M['night_promo_share_pct'] = {g: round(100*float(pm.loc[g,'NIGHT15']/pm.loc[g].sum()),1) for g in pm.index}

# Q12 rate-ratio z test (Poisson) + CI for lift
k1 = int(night_by_grp['free_delivery']); k0 = int(night_by_grp['control'])
n1 = int(users_by_grp['free_delivery']); n0 = int(users_by_grp['control'])
r1 = k1/n1; r0 = k0/n0
se_log = np.sqrt(1/k1+1/k0)
z_rr = (np.log(r1)-np.log(r0))/se_log
M['q12_rate_ratio_z'] = round(float(z_rr),2)
M['q12_rate_ratio_p'] = round(float(2*(1-stats.norm.cdf(abs(z_rr)))),6)
M['q12_lift_ci_pct'] = [round(100*float(np.exp(np.log(r1/r0)-1.96*se_log)-1),2),
                         round(100*float(np.exp(np.log(r1/r0)+1.96*se_log)-1),2)]
# frequency diff CI (Welch)
diff = float(tf.mean()-cf.mean())
se_f = np.sqrt(tf.var(ddof=1)/len(tf) + cf.var(ddof=1)/len(cf))
M['exp_freq_diff'] = round(diff,3)
M['exp_freq_diff_ci'] = [round(diff-1.96*se_f,3), round(diff+1.96*se_f,3)]
# CM diff CI (Welch)
diff_c = float(tc.mean()-cc.mean())
se_c = np.sqrt(tc.var(ddof=1)/len(tc) + cc.var(ddof=1)/len(cc))
M['exp_cm_diff_ci'] = [round(diff_c-1.96*se_c,2), round(diff_c+1.96*se_c,2)]
# AOV diff CI (Welch)
diff_a = float(ta.mean()-ca.mean())
se_a = np.sqrt(ta.var(ddof=1)/len(ta) + ca.var(ddof=1)/len(ca))
M['exp_aov_diff'] = round(diff_a,2)
M['exp_aov_diff_ci'] = [round(diff_a-1.96*se_a,2), round(diff_a+1.96*se_a,2)]

# ---------------------------------------------------------------- bonus 1: day spillover
sl_all = dlvx.copy()
night_users = set(slx[slx.band=='night'].customer_id)
other_users = set(slx.customer_id) - night_users
sl_all['is_night_user'] = sl_all.customer_id.isin(night_users)
day_orders = sl_all[sl_all.band=='day']
sp = day_orders.groupby('is_night_user').agg(
    day_orders=('order_id','size'), day_gmv=('gmv','sum'),
    users=('customer_id','nunique'), aov=('gmv','mean'))
M['bonus_spillover'] = {
    'night_users_day_orders_per_user': round(float(sp.loc[True,'day_orders']/sp.loc[True,'users']),3),
    'others_day_orders_per_user': round(float(sp.loc[False,'day_orders']/sp.loc[False,'users']),3),
    'night_users_day_aov': round(float(sp.loc[True,'aov']),2),
    'others_day_aov': round(float(sp.loc[False,'aov']),2),
    'n_night_users': int(sp.loc[True,'users']), 'n_others': int(sp.loc[False,'users']),
}
# day orders per user per week
sl_all['week_since'] = sl_all.week - 8
dupw = sl_all.drop_duplicates(subset=['customer_id','week_since','band'])
pu = dupw.groupby(['is_night_user','customer_id','band']).size().reset_index(name='n')
for b in ['day','night']:
    for flag in [True, False]:
        sub = pu[(pu.band==b)&(pu.is_night_user==flag)]
        M['bonus_spillover'][f'{b}_orders_per_user_per_week_{"nightuser" if flag else "other"}'] = round(float(sub.n.mean()),3)

# pre/post day-order behaviour of night users (do they keep ordering by day?)
# per user: day orders in 7 days BEFORE first night order vs 7 days AFTER
first_night = slx[slx.band=='night'].groupby('customer_id').date.min().rename('first_night')
day_hist = dlv[dlv.since_launch].copy()
day_hist = day_hist[day_hist.band=='day']
day_hist = day_hist.merge(first_night, on='customer_id', how='inner')
day_hist['date'] = pd.to_datetime(day_hist.date)
day_hist['first_night'] = pd.to_datetime(day_hist.first_night)
day_hist['phase'] = np.where(day_hist.date < day_hist.first_night, 'before', 'after')
day_hist['phase'] = np.where((day_hist.date - day_hist.first_night).dt.days.between(-7,7), day_hist.phase, 'far')
ph = day_hist[day_hist.phase.isin(['before','after'])]
counts = ph.groupby(['customer_id','phase']).size().unstack(fill_value=0)
b = counts.get('before', pd.Series(0, index=counts.index))
a = counts.get('after', pd.Series(0, index=counts.index))
M['bonus_day_cannibalisation'] = {
    'day_orders_per_user_week_before': round(float(b.mean()),3),
    'day_orders_per_user_week_after': round(float(a.mean()),3),
    'delta_pct': round(100*float(a.sum()/max(b.sum(),1)-1),1),
    'n_users': int(len(counts)),
    'window': 'orders within +/-7 days of the users first night order',
}

# ---------------------------------------------------------------- bonus 2: 4-week night demand forecast
night_daily = dlv[(dlv.band=='night')&(dlv.since_launch)].groupby('date').size()
night_daily.index = pd.to_datetime(night_daily.index)
night_daily = night_daily.sort_index()
full_idx = pd.date_range('2026-09-28','2026-11-22')
night_daily = night_daily.reindex(full_idx, fill_value=0)
# simple OLS: trend + day-of-week dummies
X = pd.DataFrame({'t': range(len(night_daily))})
for d in range(7):
    X[f'dow{d}'] = (night_daily.index.dayofweek == d).astype(int)
Xm = X.values; y = night_daily.values
beta, *_ = np.linalg.lstsq(np.column_stack([np.ones(len(Xm)), Xm]), y, rcond=None)
yhat = np.column_stack([np.ones(len(Xm)), Xm]) @ beta
resid = y - yhat
ss_res = float((resid**2).sum()); ss_tot = float(((y-y.mean())**2).sum())
r2 = 1 - ss_res/ss_tot
# forecast next 28 days
fidx = pd.date_range('2026-11-23','2026-12-20')
FX = pd.DataFrame({'t': range(len(night_daily), len(night_daily)+28)})
for d in range(7):
    FX[f'dow{d}'] = (fidx.dayofweek == d).astype(int)
FXm = np.column_stack([np.ones(len(FX)), FX.values])
pred = FXm @ beta
sigma = np.sqrt(ss_res/(len(y)-Xm.shape[1]))
M['bonus_forecast'] = {
    'r2': round(r2,3),
    'trend_per_day': round(float(beta[1]),3),
    'resid_sigma': round(float(sigma),2),
    'weekly_forecast': [round(float(pred[i:i+7].sum())) for i in range(0,28,7)],
    'total_4w': int(round(pred.sum())),
    'ci95_week': [round(float(pred[:7].sum()) - 1.96*sigma*np.sqrt(7)),
                  round(float(pred[:7].sum()) + 1.96*sigma*np.sqrt(7))],
    'avg_night_orders_day_actual': round(float(y.mean()),1),
    'model': 'OLS: linear trend + day-of-week dummies on nightly order counts',
}

# ---------------------------------------------------------------- dashboard cube
cube = sl.copy()
cube = cube.merge(ex[['customer_id','group']], on='customer_id', how='left')
cube['on_time'] = cube.delivered_minutes <= cube.promised_minutes
cube_cols = ['order_id','customer_id','city_std','store_id','week','date','hour','band',
             'group','gmv','discount','delivery_fee','refunded_gmv','net_revenue',
             'net_rev_after_refund','rider_cost','store_cost_alloc','contribution',
             'on_time','promised_minutes','delivered_minutes','promo_code','since_launch']
cube['promo_code'] = cube.promo_code.fillna('none')
cube[cube_cols].to_csv(D("work/cube.csv"), index=False)

# aggregate cube for dashboard (city x band x week x group)
agg = cube.groupby(['city_std','band','week','group']).agg(
    orders=('order_id','size'),
    gmv=('gmv','sum'),
    net_revenue=('net_rev_after_refund','sum'),
    rider_cost=('rider_cost','sum'),
    store_cost=('store_cost_alloc','sum'),
    contribution=('contribution','sum'),
    on_time_orders=('on_time','sum'),
    refunded_gmv=('refunded_gmv','sum'),
    customers=('customer_id','nunique'),
).reset_index()
agg['packaging_cost'] = PACK*agg.orders
agg.to_csv(D('work/cube_agg.csv'), index=False)

# KPI header numbers (all 16 weeks, delivered)
allm = dlv.copy()
allm['on_time'] = allm.on_time if 'on_time' in allm else (allm.delivered_minutes<=allm.promised_minutes)
M['kpi_all16'] = {
    'orders': int(len(allm)),
    'gmv': round(float(allm.gmv.sum()),0),
    'aov': round(float(allm.gmv.mean()),2),
    'ontime_pct': round(100*float(allm.on_time.mean()),1),
    'refund_rate_pct': round(100*float(allm.refunded_gmv.sum()/allm.gmv.sum()),2),
}

# weekly city band table for charts
weekly = cube.groupby(['week','band']).agg(orders=('order_id','size'),
                                           cm=('contribution','mean')).reset_index()
M['weekly_orders'] = {int(r.week): {r.band: int(r.orders)} for _,r in weekly.iterrows()}

# city margin table
cm_city = cube.groupby(['city_std','band']).agg(
    orders=('order_id','size'), cm_per_order=('contribution','mean'),
    net_rev=('net_rev_after_refund','mean'), rider=('rider_cost','mean'),
    store=('store_cost_alloc','mean'), aov=('gmv','mean'),
    ontime=('on_time','mean')).round(2).reset_index()
cm_city.to_csv(D('work/city_band_margins.csv'), index=False)

# ---------------------------------------------------------------- save
with open(D('work/metrics.json'),'w') as f:
    json.dump(M, f, indent=1, default=str)

# also persist cleaned delivered orders for notebook
dlv.to_csv(D("work/clean_delivered.csv"), index=False)
clean.to_csv(D("work/clean_orders.csv"), index=False)

print(json.dumps({k:v for k,v in M.items() if not isinstance(v,dict) or k in
      ['q12_night_orders_per_user','margin_by_band','exp_fee_check','bonus_spillover',
       'novelty_first4_lift','novelty_last4_lift','rand_share','bonus_day_cannibalisation']},
      indent=1, default=str)[:4000])
print('...')
print('DONE. metrics keys:', len(M))
