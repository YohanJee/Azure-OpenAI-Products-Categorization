import pandas as pd
import pyodbc
import os
from dotenv import load_dotenv

load_dotenv()

server = os.getenv("SQL_SERVER")
database = os.getenv("SQL_DATABASE")
username = os.getenv("SQL_USERNAME")
password = os.getenv("SQL_PASSWORD")

df = pd.read_csv("matched_master_ids.csv")
conn = pyodbc.connect(
        'DRIVER={ODBC Driver 17 for SQL Server};'
        f'SERVER={server};'
        f'DATABASE={database};'
        f'UID={username};'
        f'PWD={password}'
    )
cursor = conn.cursor()

for chunk in df['MasterId'].dropna().astype(int).tolist():
    try:
        cursor.execute("INSERT INTO dbo.matched_ids (MasterId) VALUES (?)", chunk)
    except:
        pass

conn.commit()
cursor.close()
conn.close()
