import os; os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, seaborn as sns, json
sns.set_theme(style="whitegrid", font_scale=0.95)
PINK,PUR,MAG,GREY="#EC4899","#7C3AED","#BE185D","#9CA3AF"

o=pd.read_csv("data/orders.csv"); s=pd.read_csv("data/stores.csv"); p=pd.read_csv("data/partners.csv"); pr=pd.read_csv("data/products.csv")
o=o.merge(s,on="store_id").merge(p,on="partner_id")

# 1 Delay rate & orders by hour
h=o.groupby("order_hour").agg(orders=("order_id","count"),delay=("is_delayed","mean")).reset_index(); h["delay"]*=100
fig,ax=plt.subplots(figsize=(9,4.2)); ax.bar(h.order_hour,h.orders,color="#E9D5FF",label="Orders"); ax.set_ylabel("Orders"); ax.set_xlabel("Hour of day")
ax2=ax.twinx(); ax2.plot(h.order_hour,h.delay,color=MAG,marker="o",lw=2,label="Delay rate %"); ax2.set_ylabel("Delay rate (%)"); ax2.grid(False)
ax.set_title("Delays spike in the morning and evening peaks"); fig.tight_layout(); fig.savefig("charts/01_delay_by_hour.png",dpi=160); plt.close()

# 2 Heatmap store x hour
hm=o[o.order_hour.between(7,23)].pivot_table(index="store_name",columns="order_hour",values="is_delayed",aggfunc="mean")*100
fig,ax=plt.subplots(figsize=(10,4.2)); sns.heatmap(hm,cmap="RdPu",annot=True,fmt=".0f",cbar_kws={"label":"Delay rate %"},ax=ax,annot_kws={"size":7})
ax.set_title("Delay rate (%) by store and hour"); ax.set_xlabel("Hour"); ax.set_ylabel(""); fig.tight_layout(); fig.savefig("charts/02_store_hour_heatmap.png",dpi=160); plt.close()

# 3 Delivery time breakdown on-time vs delayed
b=o.groupby("is_delayed")[["prep_time_min","partner_wait_min","travel_time_min"]].mean(); b.index=["On-time","Delayed"]
fig,ax=plt.subplots(figsize=(7,3.8)); b.plot(kind="barh",stacked=True,color=[PUR,PINK,"#FBCFE8"],ax=ax)
ax.legend(["Order prep","Partner wait","Travel"],loc="lower right"); ax.set_xlabel("Avg minutes"); ax.set_title("Where the time goes"); fig.tight_layout(); fig.savefig("charts/03_time_breakdown.png",dpi=160); plt.close()

# 4 Partner peak vs off-peak delay
pp=o.assign(period=np.where(o.is_peak_hour==1,"Peak","Off-peak")).groupby(["partner_name","period"]).is_delayed.mean().mul(100).reset_index()
fig,ax=plt.subplots(figsize=(7,4)); sns.barplot(data=pp,x="partner_name",y="is_delayed",hue="period",palette=[GREY,MAG],ax=ax)
ax.set_ylabel("Delay rate (%)"); ax.set_xlabel(""); ax.set_title("Delivery partner performance"); fig.tight_layout(); fig.savefig("charts/04_partner_delay.png",dpi=160); plt.close()

# 5 Top OOS products
t=o[o.has_oos_item==1].merge(pr,left_on="oos_product_id",right_on="product_id").product_name.value_counts().head(10)[::-1]
fig,ax=plt.subplots(figsize=(7,4)); ax.barh(t.index,t.values,color=PUR); ax.set_title("Top 10 out-of-stock products (orders affected)"); fig.tight_layout(); fig.savefig("charts/05_top_oos_products.png",dpi=160); plt.close()

# 6 Distance band
o["band"]=pd.cut(o.distance_km,[0,1,2,3,10],labels=["0-1 km","1-2 km","2-3 km","3+ km"],right=False)
d=o.groupby("band",observed=True).is_delayed.mean().mul(100)
fig,ax=plt.subplots(figsize=(6,3.8)); ax.bar(d.index.astype(str),d.values,color=PINK); ax.set_ylabel("Delay rate (%)"); ax.set_title("Delay rate by delivery distance")
for i,v in enumerate(d.values): ax.text(i,v+1,f"{v:.0f}%",ha="center")
fig.tight_layout(); fig.savefig("charts/06_distance_band.png",dpi=160); plt.close()

# What-if scenarios
base=o.is_delayed.mean()*100
def delay_rate(df): return (df.delivery_time_min>df.promised_min).mean()*100
# A: +25% picking capacity at stores (reduces load ratio)
a=o.copy(); old=np.clip(a.store_load_ratio-0.85,0,None); new=np.clip(a.store_load_ratio/1.25-0.85,0,None)
a["delivery_time_min"]=a.delivery_time_min-5.5*(old-new); A=delay_rate(a)
# B: peak partner wait for QuickWheels/ZipFleet brought to SwiftRide level
swift=o[(o.partner_name=="SwiftRide")&(o.is_peak_hour==1)].partner_wait_min.mean()
b2=o.copy(); m=(b2.partner_name!="SwiftRide")&(b2.is_peak_hour==1)
b2.loc[m,"partner_wait_min"]=np.minimum(b2.loc[m,"partner_wait_min"],swift)
b2["delivery_time_min"]=b2.prep_time_min+b2.partner_wait_min+b2.travel_time_min; B=delay_rate(b2)
# C: keep top-9 OOS items in stock (removes OOS prep penalty 1.8 min)
c=o.copy(); top=t.index.tolist(); m=c.has_oos_item==1; c.loc[m,"delivery_time_min"]-=1.8; C=delay_rate(c)
# D: all three
dd=b2.copy(); dd["delivery_time_min"]=dd.delivery_time_min-5.5*(old-new); dd.loc[dd.has_oos_item==1,"delivery_time_min"]-=1.8; D=delay_rate(dd)
sc=pd.Series({"Baseline":base,"+25% picking capacity":A,"Fix partner peak wait":B,"Keep top items in stock":C,"All three combined":D})
fig,ax=plt.subplots(figsize=(8,3.8)); ax.barh(sc.index[::-1],sc.values[::-1],color=[MAG]+[PUR]*3+[GREY][::-1][:1] if False else [PUR,PUR,PUR,PUR,GREY])
for i,v in enumerate(sc.values[::-1]): ax.text(v+.3,i,f"{v:.1f}%",va="center")
ax.set_xlabel("Projected delay rate (%)"); ax.set_title("What-if: impact of fixes (simple simulation)"); fig.tight_layout(); fig.savefig("charts/07_scenarios.png",dpi=160); plt.close()
print(sc.round(1).to_string())
json.dump({k:round(v,1) for k,v in sc.items()},open("data/scenarios.json","w"),indent=2)
