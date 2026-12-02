import os; os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
"""Loads CSVs into SQLite and runs every query in sql/02_analysis_queries.sql (quick validation)."""
import sqlite3, pandas as pd, re
con = sqlite3.connect(":memory:")
for t in ["stores","partners","products","orders"]:
    pd.read_csv(f"data/{t}.csv").to_sql(t, con, index=False)
sql = open("sql/02_analysis_queries.sql").read()
for block in re.split(r"-- ===== ", sql)[1:]:
    title, _, q = block.partition("=====")
    print("\n###", title.strip()); print(pd.read_sql(q.strip(), con).head(12).to_string(index=False))
