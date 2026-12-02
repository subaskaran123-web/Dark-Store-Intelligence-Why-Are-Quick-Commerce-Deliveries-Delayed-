# Power BI Dashboard Guide (build in Power BI Desktop)

## 1. Load data
Get Data → Text/CSV → load `orders`, `stores`, `partners`, `products`.
In Power Query: set `order_date` to Date type; change `order_hour` to Whole Number.

## 2. Data model (star schema)
- `orders[store_id]` → `stores[store_id]` (many-to-one)
- `orders[partner_id]` → `partners[partner_id]` (many-to-one)
- `orders[oos_product_id]` → `products[product_id]` (many-to-one, ignore 0 = no stock-out)
- Create a `Date` table: `Date = CALENDAR(MIN(orders[order_date]), MAX(orders[order_date]))` and relate it to `orders[order_date]`.

## 3. DAX measures
```DAX
Total Orders      = COUNTROWS(orders)
Delayed Orders    = CALCULATE(COUNTROWS(orders), orders[is_delayed] = 1)
Delay Rate %      = DIVIDE([Delayed Orders], [Total Orders])
Avg Delivery Min  = AVERAGE(orders[delivery_time_min])
Avg Prep Min      = AVERAGE(orders[prep_time_min])
Avg Partner Wait  = AVERAGE(orders[partner_wait_min])
Avg Travel Min    = AVERAGE(orders[travel_time_min])
Avg Delay When Late = CALCULATE(AVERAGE(orders[delay_min]), orders[is_delayed] = 1)

Peak Delay Rate % = CALCULATE([Delay Rate %], orders[is_peak_hour] = 1)
Off-Peak Delay %  = CALCULATE([Delay Rate %], orders[is_peak_hour] = 0)

OOS Orders        = CALCULATE(COUNTROWS(orders), orders[has_oos_item] = 1)
OOS Rate %        = DIVIDE([OOS Orders], [Total Orders])

Avg Load Ratio    = AVERAGE(orders[store_load_ratio])
Overloaded Orders = CALCULATE(COUNTROWS(orders), orders[store_load_ratio] > 1)

Delay Rate 7D Avg =
AVERAGEX(DATESINPERIOD('Date'[Date], MAX('Date'[Date]), -7, DAY), [Delay Rate %])

Distance Band =  -- calculated column on orders
SWITCH(TRUE(), orders[distance_km] < 1, "0-1 km", orders[distance_km] < 2, "1-2 km",
       orders[distance_km] < 3, "2-3 km", "3+ km")
```

## 4. Report pages
**Page 1: Executive overview**
- KPI cards: Total Orders, Delay Rate %, Avg Delivery Min, OOS Rate %
- Line chart: Delay Rate % and Delay Rate 7D Avg by Date
- Column + line chart: Total Orders (columns) and Delay Rate % (line) by `order_hour`
- Slicers: Date, Store, Partner, Peak / Off-peak

**Page 2: Store bottlenecks**
- Matrix heatmap: rows = store_name, columns = order_hour, values = Delay Rate % (conditional formatting, pink scale)
- Bar chart: Avg Prep Min by store; scatter: Avg Load Ratio vs Delay Rate %
- Table: stores ranked by Delay Rate %

**Page 3: Partners and distance**
- Clustered column: Delay Rate % by partner, split by period (peak vs off-peak)
- Stacked bar: Avg Prep / Partner Wait / Travel (on-time vs delayed)
- Column chart: Delay Rate % by Distance Band

**Page 4: Stock-outs**
- Bar chart: top 10 products by OOS Orders
- Cards: Avg Prep Min with vs without an OOS item
- Decomposition tree: Delay Rate % → Store → Hour → Partner

## 5. Design tips
Use a pink/purple palette (#EC4899, #7C3AED, #BE185D), keep 4–5 visuals per page, and use tooltips for details. Add a "Key insights" text box on each page with 2–3 takeaways.
