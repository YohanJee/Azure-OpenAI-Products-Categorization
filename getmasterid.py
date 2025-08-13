import pandas as pd
import pyodbc
import os
from dotenv import load_dotenv

load_dotenv()

# Load Mn_codei list
mn_df = pd.read_csv("merged_mn_codei.csv")
mn_codes = mn_df["Mn_codei"].dropna().unique().tolist()

print(f"Loaded {len(mn_codes)} Mn_codei values")

# MSSQL connection setup
server = os.getenv("SQL_SERVER")
database = os.getenv("SQL_DATABASE")
username = os.getenv("SQL_USERNAME")
password = os.getenv("SQL_PASSWORD")

conn = pyodbc.connect(
    'DRIVER={ODBC Driver 17 for SQL Server};'
    f'SERVER={server};'
    f'DATABASE={database};'
    f'UID={username};'
    f'PWD={password}'
)

cursor = conn.cursor()

# Chunk the Mn_codei list to avoid SQL parameter limits
chunk_size = 1000
master_ids = []

for i in range(0, len(mn_codes), chunk_size):
    chunk = mn_codes[i:i+chunk_size]
    placeholders = ",".join("?" for _ in chunk)
    query = f"""
        SELECT DISTINCT MasterId
        FROM dbo.partlist_item
        WHERE Mn_codei IN ({placeholders})
    """
    cursor.execute(query, *chunk)
    rows = cursor.fetchall()
    master_ids.extend([row[0] for row in rows])

conn.close()

# Save to CSV
master_id_df = pd.DataFrame(master_ids, columns=["MasterId"])
master_id_df.to_csv("matched_master_ids.csv", index=False)

print(f"Found {len(master_ids)} matching MasterId values")
print("Saved to 'matched_master_ids.csv'")
