#!/usr/bin/env python3
"""Run DuckDB queries for the 12 questions + M2 tables, cross-check vs pipeline metrics."""
import json, os
import duckdb, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ORDERS = os.path.join(HERE, '..', 'data', 'orders.csv').replace('\\','/')
EXP = os.path.join(HERE, '..', 'data', 'experiment_assignment.csv').replace('\\','/')
STORES = os.path.join(HERE, '..', 'data', 'stores.csv').replace('\\','/')

con = duckdb.connect()
con.execute("SET TimeZone='UTC'")
sql = open(os.path.join(HERE, 'queries.sql')).read()
# split on statements: run the view-creating parts first (up to the Q1 comment marker)
header = sql[:sql.index('-- Q1:')].replace('{ORDERS}', ORDERS).replace('{STORES}', STORES).replace('{EXP}', EXP)
con.execute(header)

M = json.load(open(os.path.join(HERE, '..', 'work', 'metrics.json')))
R = {}

def q(name, sql_one, cols=1):
    df = con.execute(sql_one).fetchdf()
    R[name] = df.to_dict('records')
    return df

# Q1
q('q1', "SELECT count(*) AS q1_delivered_orders FROM dlv;")
# Q2
q('q2', """SELECT city_std, round(sum(gmv - refunded),2) AS net_gmv, rank() OVER (ORDER BY sum(gmv-refunded) DESC) AS rank
FROM dlv_margin WHERE created_ist >= TIMESTAMP '2026-09-28' GROUP BY 1 ORDER BY net_gmv DESC;""")
# Q3
q('q3', """SELECT round(100.0*sum(CASE WHEN hour(created_ist) < 4 THEN 1 ELSE 0 END)/count(*),2) AS night_share_pct,
count(*) AS orders_since_launch FROM dlv_margin WHERE created_ist >= TIMESTAMP '2026-09-28';""")
# Q4
q('q4', """SELECT CASE WHEN hour(created_ist) < 4 THEN 'night' ELSE 'day' END AS band, round(avg(gmv),2) AS aov,
count(*) AS orders FROM dlv_margin WHERE created_ist >= TIMESTAMP '2026-09-28' GROUP BY 1;""")
# Q5
q('q5', """SELECT CASE WHEN hour(created_ist) < 4 THEN 'night' ELSE 'day' END AS band,
round(100.0*avg(CASE WHEN delivered_minutes <= promised_minutes THEN 1.0 ELSE 0 END),2) AS on_time_pct,
count(*) AS orders FROM dlv_margin WHERE created_ist >= TIMESTAMP '2026-09-28' GROUP BY 1;""")
# Q6
q('q6', """SELECT CASE WHEN hour(created_ist) < 4 THEN 'night' ELSE 'day' END AS band, count(*) AS orders,
round(avg(contribution),2) AS cm_per_order, round(sum(contribution),0) AS cm_total
FROM dlv_margin WHERE created_ist >= TIMESTAMP '2026-09-28' GROUP BY 1;""")
# Q7
q('q7', """SELECT city_std, round(avg(contribution),2) AS cm_per_night_order FROM dlv_margin
WHERE created_ist >= TIMESTAMP '2026-09-28' AND hour(created_ist) < 4 GROUP BY 1 ORDER BY cm_per_night_order;""")
# Q8
q('q8', """WITH per_cust AS (SELECT customer_id, count(*) AS n FROM dlv_margin
WHERE created_ist >= TIMESTAMP '2026-09-28' AND hour(created_ist) < 4 GROUP BY 1)
SELECT count(*) AS night_customers, round(100.0*avg(CASE WHEN n>=2 THEN 1.0 ELSE 0 END),2) AS night_repeat_pct FROM per_cust;""")
# Q9
q('q9', """SELECT CASE WHEN hour(created_ist) < 4 THEN 'night' ELSE 'day' END AS band,
round(100.0*sum(refunded)/sum(gmv),2) AS refund_rate_pct,
round(sum(refunded),0) AS refunded_gmv FROM dlv_margin WHERE created_ist >= TIMESTAMP '2026-09-28' GROUP BY 1;""")
# Q10
q('q10', f"""SELECT count(*) AS q10_duplicates_removed FROM (
SELECT order_id FROM read_csv('{ORDERS}',header=true) WHERE is_test=false
EXCEPT ALL
SELECT DISTINCT order_id FROM read_csv('{ORDERS}',header=true) WHERE is_test=false);""")
# Q11
q('q11', "SELECT count(*) AS q11_utc_rows, count(*) FILTER (WHERE source_system='legacy_pos') AS legacy_rows FROM read_csv('{ORDERS}',header=true,types={'created_at':'VARCHAR'}) WHERE created_at LIKE '%Z';".replace('{ORDERS}', ORDERS))
# Q12
q('q12', f"""WITH night AS (SELECT customer_id, count(*) AS n FROM dlv_margin
WHERE created_ist >= TIMESTAMP '2026-09-28' AND hour(created_ist) < 4 GROUP BY 1),
assigned AS (SELECT customer_id, experiment_group AS grp FROM read_csv('{EXP}',header=true))
SELECT a.grp, round(sum(coalesce(nn.n,0))::DECIMAL(18,4)/count(*),4) AS night_orders_per_user, count(*) AS users
FROM assigned a LEFT JOIN night nn ON nn.customer_id=a.customer_id GROUP BY a.grp;""")

# M2: city x band margins
q('m2_city_band', """SELECT city_std, CASE WHEN hour(created_ist) < 4 THEN 'night' ELSE 'day' END AS band,
count(*) AS orders, round(avg(gmv),2) AS aov,
round(avg(0.22*(gmv-discount)+delivery_fee-0.22*refunded),2) AS net_rev_per_order,
round(avg(rider_cost),2) AS rider_per_order,
round(avg(contribution),2) AS cm_per_order
FROM dlv_margin WHERE created_ist >= TIMESTAMP '2026-09-28' GROUP BY 1,2 ORDER BY 1,2;""")

# store-night verification
q('store_nights', f"""SELECT count(*) AS store_nights, sum(n_orders) AS orders, round(avg(n_orders),1) AS avg_orders
FROM (SELECT s.store_id, d.date, coalesce(o.n_orders,0) AS n_orders
FROM (SELECT DISTINCT store_id FROM read_csv('{STORES}',header=true) WHERE night_enabled) s
CROSS JOIN (SELECT DISTINCT date(created_ist) AS date FROM dlv
            WHERE created_ist >= TIMESTAMP '2026-09-28' AND hour(created_ist) < 4) d
LEFT JOIN (SELECT store_id, date(created_ist) AS date, count(*) AS n_orders FROM dlv
           WHERE created_ist >= TIMESTAMP '2026-09-28' AND hour(created_ist) < 4 GROUP BY 1,2) o
ON o.store_id=s.store_id AND o.date=d.date);""")

# ---------------- cross-check vs pipeline ----------------
def close(a, b, tol=1.5):
    return abs(float(a)-float(b)) <= tol
checks = {
  'Q1': (R['q1'][0]['q1_delivered_orders'], M['q1_delivered_total']),
  'Q3': (R['q3'][0]['night_share_pct'], M['q3_night_share_pct']),
  'Q4 night': (R['q4'][0]['aov'] if R['q4'][0]['band']=='night' else R['q4'][1]['aov'], M['q4_aov_night']),
  'Q4 day': ([r for r in R['q4'] if r['band']=='day'][0]['aov'], M['q4_aov_day']),
  'Q5 night': ([r for r in R['q5'] if r['band']=='night'][0]['on_time_pct'], M['q5_ontime_night_pct']),
  'Q5 day': ([r for r in R['q5'] if r['band']=='day'][0]['on_time_pct'], M['q5_ontime_day_pct']),
  'Q6 night cm': ([r for r in R['q6'] if r['band']=='night'][0]['cm_per_order'], M['margin_by_band']['night']['cm_per_order']),
  'Q6 day cm': ([r for r in R['q6'] if r['band']=='day'][0]['cm_per_order'], M['margin_by_band']['day']['cm_per_order']),
  'Q8': (R['q8'][0]['night_repeat_pct'], M['q8_repeat_pct']),
  'Q9 night': ([r for r in R['q9'] if r['band']=='night'][0]['refund_rate_pct'], M['q9_refund_rate_night']),
  'Q9 day': ([r for r in R['q9'] if r['band']=='day'][0]['refund_rate_pct'], M['q9_refund_rate_day']),
  'Q10': (R['q10'][0]['q10_duplicates_removed'], M['dup_rows_removed']),
  'Q11': (R['q11'][0]['q11_utc_rows'], M['utc_rows_raw']),
  'Q12 fd': ([r for r in R['q12'] if r['grp']=='free_delivery'][0]['night_orders_per_user'], M['q12_night_orders_per_user']['free_delivery']),
  'Q12 ct': ([r for r in R['q12'] if r['grp']=='control'][0]['night_orders_per_user'], M['q12_night_orders_per_user']['control']),
}
print(f"{'check':12s} {'SQL':>14s} {'pipeline':>14s}  ok")
all_ok = True
for k,(a,b) in checks.items():
    ok = close(a,b); all_ok &= ok
    print(f"{k:12s} {a:>14} {b:>14}  {'OK' if ok else 'MISMATCH'}")
# Q2 & Q7 compare dicts
q2_sql = {r['city_std']: r['net_gmv'] for r in R['q2']}
for c,v in M['q2_net_gmv_by_city'].items():
    assert abs(q2_sql[c]-v) < 1.0, f"Q2 {c}: {q2_sql[c]} vs {v}"
print("Q2 all cities OK; rank:", [r['city_std'] for r in R['q2']])
q7_sql = {r['city_std']: r['cm_per_night_order'] for r in R['q7']}
for c,v in M['q7_city_cm_night'].items():
    assert abs(q7_sql[c]-v) < 1.0, f"Q7 {c}: {q7_sql[c]} vs {v}"
print("Q7 all cities OK; worst:", R['q7'][0]['city_std'])
print("store-nights:", R['store_nights'])
print("M2 city x band:")
print(pd.DataFrame(R['m2_city_band']).to_string(index=False))
print("\nALL CROSS-CHECKS", "PASSED" if all_ok else "FAILED")
json.dump(R, open(os.path.join(HERE, '..', 'work', 'sql_answers.json'),'w'), indent=1, default=str)
