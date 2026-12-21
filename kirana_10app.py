"""Kirana10 Round 1, Part A. Usage: python kirana10_part_a.py <folder with the 6 CSVs>"""
import sys
import pandas as pd

D = sys.argv[1] if len(sys.argv) > 1 else "."
load = lambda n: pd.read_csv(f"{D}/{n}.csv").drop_duplicates()
o, c, r = load("orders"), load("customers"), load("refunds")
m, s = load("marketing_spend"), load("app_sessions_daily")
IST = pd.Timedelta(hours=5, minutes=30)
ist = lambda x: pd.to_datetime(x, utc=True, format="mixed").dt.tz_localize(None) + IST

# ---- cleaning ----
o = o[~o.customer_id.astype(str).str.startswith("QA") & (o.store_id != "S000")].copy()
c = c[~c.customer_id.astype(str).str.startswith("QA")].copy()
print("Repeated order_ids left (should be 0):", o.order_id.duplicated().sum())
o["ts"] = ist(o.order_ts_utc)
o = o[(o.ts >= "2026-04-01") & (o.ts < "2026-12-01")].copy()
paise = o.gmv / o["items"] > 2000          # new POS stores appear to bill in paise
print("Rows converted from paise, by store (CHECK THIS):\n",
      o[paise].groupby("store_id").ts.agg(["count", "min", "max"]))
o.loc[paise, ["gmv", "discount", "delivery_fee"]] /= 100
for col in ["status", "coupon_code", "payment_method"]:
    print(col, o[col].unique())

d = o[o.status == "delivered"].copy()
d["net"] = d.gmv - d.discount.fillna(0) + d.delivery_fee.fillna(0)
d["refund"] = d.order_id.map(r.groupby("order_id").amount_inr.sum()).fillna(0)
d["cm"] = (d.net - 0.76 * d.gmv - (32 + 1.5 * d.delivered_minutes) - 6
           - 0.018 * d.net * d.payment_method.isin(["UPI", "card"]) - d.refund)
d["late"] = d.delivered_minutes > d.promised_minutes + 5
d["month"] = d.ts.dt.month

print("\nA1", len(d))
print("A2", round(d[d.month == 10].net.sum()))
print("A3 Sep %.2f | Nov %.2f" % (d[d.month == 9].cm.mean(), d[d.month == 11].cm.mean()))

# ---- A4, A5 ----
d = d.sort_values(["customer_id", "ts"])
d["n"] = d.groupby("customer_id").cumcount()
d["next_ts"] = d.groupby("customer_id").ts.shift(-1)
new = set(c[ist(c.signup_ts_utc) >= "2026-04-01"].customer_id)
f = d[(d.n == 0) & d.customer_id.isin(new)].copy()
f["rep"] = (f.next_ts - f.ts) <= pd.Timedelta(hours=720)
j = f[f.month == 7]
print("A4 cohort", len(j), "repeat %.2f%%" % (100 * j.rep.mean()))
a = f[f.month.between(4, 8)].groupby("late").rep.mean() * 100
print("A5 late %.2f%% | on-time %.2f%%" % (a[True], a[False]))

# ---- A6 ----
store = d[d.month == 11].groupby("store_id").late.mean().idxmax()
x = d[d.store_id == store]
w = x.groupby((x.ts - pd.to_timedelta(x.ts.dt.weekday, unit="D")).dt.date).late.mean()
print("A6", store, w[w > 0.25].index.min())

# ---- A7: candidates only, inspect before answering ----
d["has_ref"] = d.refund > 0
rid = d.groupby("rider_id").has_ref.agg(["size", "mean"]).sort_values("mean", ascending=False)
print("\nA7 riders by refund rate (look for a clear jump):\n", rid[rid["size"] >= 30].head(15))
p = d.has_ref.mean()
z = (rid["mean"] - p) / (p * (1 - p) / rid["size"]) ** 0.5
bad = list(rid[(z > 6) & (rid["mean"] > 2 * p)].index)
g = d[d.rider_id.isin(bad)].groupby("customer_id").has_ref.agg(["sum", "mean"])
ring = g[(g["sum"] >= 3) & (g["mean"] >= 0.5)].index
print("A7 riders", bad, "| accounts", len(ring),
      "| refunded", round(d[d.customer_id.isin(ring)].refund.sum()))
print("Shared devices/pincodes in group:",
      c[c.customer_id.isin(ring)][["device_id", "pincode"]].nunique().to_dict())

# ---- A8 ----
s = s[s.date_ist.astype(str).between("2026-09-01", "2026-11-30")].copy()
s["app_version"] = s.app_version.astype(float)
t = s.groupby("app_version")[["orders_placed", "sessions"]].sum()
conv = 100 * t.orders_placed / t.sessions
k = s.groupby(["city", "app_version"])[["orders_placed", "sessions"]].sum()
cv = (100 * k.orders_placed / k.sessions).unstack()
wt = k.sessions.unstack()[5.0].fillna(0)
diff = (cv[5.0] - cv[4.9]).dropna()
diff = (diff * wt[diff.index]).sum() / wt[diff.index].sum()
print("\nA8 4.9 %.3f%% | 5.0 %.3f%% | diff %.3f pp |" % (conv[4.9], conv[5.0], diff),
      "better" if diff > 0 else "worse")

# ---- A9 ----
fest = d[d.coupon_code == "FEST50"]
old = set(d[d.ts < "2026-10-01"].customer_id)
ex = fest[fest.customer_id.isin(old)]
e = d[d.customer_id.isin(set(ex.customer_id))]
print("A9 %.2f%% | Aug-Sep %.2f | Oct-Nov %.2f" % (
    100 * len(ex) / len(fest), e[e.month.isin([8, 9])].gmv.mean(),
    e[e.month.isin([10, 11])].gmv.mean()))

# ---- A10 ----
spend = m[m.date_ist.astype(str).str.startswith("2026-10")].groupby("channel").spend_inr.sum()
su = ist(c.signup_ts_utc)
n = c[(su >= "2026-10-01") & (su < "2026-11-01")].acquisition_channel.value_counts()
cac = (spend / n).reindex(["google_ads", "meta_ads", "referral", "influencer"])
print("A10", cac.round(2).to_dict(), "| cheapest", cac.idxmin(), "| costliest", cac.idxmax())