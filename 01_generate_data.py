import os; os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
"""Generates a SYNTHETIC quick-commerce dataset (no real company data)."""
import numpy as np, pandas as pd
rng = np.random.default_rng(42)

stores = pd.DataFrame({
 "store_id": range(1, 9),
 "store_name": ["Anna Nagar","T Nagar","Velachery","Adyar","OMR Sholinganallur","Porur","Tambaram","Nungambakkam"],
 "pickers_capacity_per_hr": [14,12,10,12,9,10,8,11],
 "order_share": [.16,.15,.13,.13,.12,.11,.08,.12],
})
partners = pd.DataFrame({
 "partner_id": [1,2,3],
 "partner_name": ["SwiftRide","QuickWheels","ZipFleet"],
 "base_wait_min": [2.0, 3.0, 4.3],
 "peak_wait_add": [1.2, 2.6, 4.2],
 "speed_kmph": [19, 18, 16.5],
 "order_share": [.38,.34,.28],
})
cats = {"Dairy":["Milk 500ml","Curd 400g","Paneer 200g","Butter 100g"],
        "Bakery":["Bread","Pav","Cake Slice"],
        "Fresh":["Tomato 1kg","Onion 1kg","Banana","Coriander","Curry Leaves"],
        "Frozen":["Ice Cream Tub","Frozen Peas","Ice Cubes"],
        "Snacks":["Chips","Biscuits","Namkeen","Chocolate"],
        "Beverages":["Cola 750ml","Packaged Water","Energy Drink","Cold Coffee"],
        "Staples":["Eggs (6)","Atta 1kg","Rice 1kg","Oil 1L","Sugar 1kg"],
        "Personal Care":["Shampoo","Toothpaste","Soap"]}
rows=[]; pid=1
for k,v in cats.items():
    for p in v: rows.append((pid,p,k)); pid+=1
products = pd.DataFrame(rows, columns=["product_id","product_name","category"])
oos_w = np.ones(len(products))
for name,w in {"Milk 500ml":7,"Bread":6,"Eggs (6)":6,"Ice Cream Tub":5,"Curd 400g":4,"Tomato 1kg":4,"Cola 750ml":3,"Ice Cubes":4,"Paneer 200g":3}.items():
    oos_w[(products.product_name==name).values]=w
oos_w/=oos_w.sum()

N = 30000
dates = pd.date_range("2026-09-01","2026-10-30")
hour_w = np.array([0,0,0,0,0,0,0,.4,1.2,1.6,1.3,1.0,1.1,1.2,1.0,.9,1.0,1.4,2.0,2.4,2.6,2.2,1.4,.6])
hour_w/=hour_w.sum()
order_date = rng.choice(dates, N)
hour = rng.choice(24, N, p=hour_w)
minute = rng.integers(0,60,N)
store_id = rng.choice(stores.store_id, N, p=stores.order_share)
partner_id = rng.choice(partners.partner_id, N, p=partners.order_share)
items = np.clip(rng.poisson(3.2,N)+1,1,12)
dist = np.clip(rng.gamma(4,0.45,N),0.3,6.0)
df = pd.DataFrame({"order_id":np.arange(1,N+1),"order_date":pd.to_datetime(order_date),"order_hour":hour,
                   "order_minute":minute,"store_id":store_id,"partner_id":partner_id,"items_count":items,"distance_km":dist.round(2)})
df["is_weekend"]=(df.order_date.dt.dayofweek>=5).astype(int)
df["is_peak_hour"]=df.order_hour.isin([8,9,10,18,19,20,21]).astype(int)

load = df.groupby(["store_id","order_date","order_hour"]).order_id.transform("count")
cap = df.store_id.map(stores.set_index("store_id").pickers_capacity_per_hr)
df["store_load_ratio"]=(load/cap*1.55).round(2)

p_oos = np.where(df.is_peak_hour==1,0.115,0.065)
df["has_oos_item"]=(rng.random(N)<p_oos).astype(int)
df["oos_product_id"]=np.where(df.has_oos_item==1, rng.choice(products.product_id,N,p=oos_w), 0)

over = np.clip(df.store_load_ratio-0.85,0,None)
df["prep_time_min"]=(2.2+0.55*df.items_count+5.5*over+1.8*df.has_oos_item+rng.normal(0,0.9,N)).clip(1.5).round(1)
pr = partners.set_index("partner_id")
wait = df.partner_id.map(pr.base_wait_min)+df.is_peak_hour*df.partner_id.map(pr.peak_wait_add)+rng.exponential(0.9,N)
df["partner_wait_min"]=wait.round(1)
traffic = 1+0.28*df.order_hour.isin([8,9,18,19,20,21]).astype(int)+0.05*df.is_weekend
df["travel_time_min"]=(df.distance_km/df.partner_id.map(pr.speed_kmph)*60*traffic+rng.normal(0,0.8,N)).clip(1).round(1)
df["delivery_time_min"]=(df.prep_time_min+df.partner_wait_min+df.travel_time_min).round(1)
df["promised_min"]=20
df["is_delayed"]=(df.delivery_time_min>df.promised_min).astype(int)
df["delay_min"]=(df.delivery_time_min-df.promised_min).clip(0).round(1)
df["order_value_inr"]=(df.items_count*rng.normal(95,25,N)).clip(60).round(0)
df=df.sort_values(["order_date","order_hour","order_minute"]).reset_index(drop=True)
df["order_id"]=np.arange(1,N+1)
df["order_date"]=df.order_date.dt.strftime("%Y-%m-%d")

df.to_csv("data/orders.csv",index=False)
stores[["store_id","store_name","pickers_capacity_per_hr"]].to_csv("data/stores.csv",index=False)
partners[["partner_id","partner_name"]].to_csv("data/partners.csv",index=False)
products.to_csv("data/products.csv",index=False)
print(df.shape, "delayed %:", round(df.is_delayed.mean()*100,1), "avg time:", round(df.delivery_time_min.mean(),1))
print(df.groupby("is_peak_hour")[["prep_time_min","partner_wait_min","travel_time_min","delivery_time_min","is_delayed"]].mean().round(2))
