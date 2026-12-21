"""Sep -> Nov CM per order bridge. Keep beside kirana_10app.py and run: python margin_bridge.py"""
import io, contextlib, sys
import matplotlib.pyplot as plt
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("kirana_10app.py", encoding="utf-8").read())

b = d[d.month.isin([9, 11])].copy()
in_ring = b.customer_id.isin(ring)
b["Discounts"] = -b.discount.fillna(0)
b["Delivery fee"] = b.delivery_fee.fillna(0)
b["Basket margin (24% of GMV)"] = 0.24 * b.gmv
b["Rider payout (minutes)"] = -(32 + 1.5 * b.delivered_minutes)
b["Payment fee + packaging"] = -6 - 0.018 * b.net * b.payment_method.isin(["UPI", "card"])
b["Refunds: fraud group"] = -b.refund.where(in_ring, 0)
b[f"Refunds: store {store}"] = -b.refund.where(~in_ring & (b.store_id == store), 0)
b["Refunds: others"] = -b.refund.where(~in_ring & (b.store_id != store), 0)
cols = list(b.columns[-8:])
avg = b.groupby("month")[cols].mean()
delta = (avg.loc[11] - avg.loc[9]).sort_values()
start, end = d[d.month == 9].cm.mean(), d[d.month == 11].cm.mean()
print(delta.round(2).to_string())
print("Sep %.2f + changes %.2f = Nov %.2f (actual %.2f)" % (start, delta.sum(), start + delta.sum(), end))

# extra diagnosis
z = d[d.month.isin([9, 11])]
g = z.assign(fest=z.coupon_code.eq("FEST50"), b=z.store_id.eq(store)).groupby(["month", "b"])
print(g[["delivered_minutes", "late", "discount", "gmv", "cm"]].mean().round(2))
print("FEST50 share / CM:\n", z.groupby(["month", z.coupon_code.fillna("none")]).cm.agg(["size", "mean"]).round(2))

fig, ax = plt.subplots(figsize=(13, 6))
level = start
ax.bar(0, start, color="grey")
for i, (name, v) in enumerate(delta.items(), 1):
    ax.bar(i, v, bottom=level, color="seagreen" if v > 0 else "firebrick")
    ax.text(i, max(level, level + v) + 2, f"{v:+.1f}", ha="center")
    level += v
ax.bar(len(delta) + 1, end, color="grey")
ax.text(0, start + 2, f"{start:.1f}", ha="center")
ax.text(len(delta) + 1, 2, f"{end:.1f}", ha="center")
labels = ["Sep CM"] + [n.replace(" (", "\n(").replace(": ", ":\n") for n in delta.index] + ["Nov CM"]
ax.set_xticks(range(len(labels)), labels, fontsize=8)
ax.axhline(0, color="black", lw=0.8)
ax.set_title("Contribution margin per delivered order, Sep to Nov 2026 (₹)")
plt.tight_layout()
plt.savefig("margin_bridge.png", dpi=160)
