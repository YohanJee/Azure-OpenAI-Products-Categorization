import azure.functions as func
import pyodbc
import pandas as pd
from openai import AzureOpenAI
import time
import logging
import os
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Azure OpenAI configuration
openai_configs = [
    {
        "endpoint": os.getenv("AZURE_OPENAI_ENDPOINT_1"),
        "api_key": os.getenv("AZURE_OPENAI_API_KEY_1"),
        "deployment": os.getenv("AZURE_OPENAI_DEPLOYMENT_1"),
        "api_version": os.getenv("AZURE_OPENAI_API_VERSION")
    },
    {
        "endpoint": os.getenv("AZURE_OPENAI_ENDPOINT_2"),
        "api_key": os.getenv("AZURE_OPENAI_API_KEY_2"),
        "deployment": os.getenv("AZURE_OPENAI_DEPLOYMENT_2"),
        "api_version": os.getenv("AZURE_OPENAI_API_VERSION")
    },
    {
        "endpoint": os.getenv("AZURE_OPENAI_ENDPOINT_3"),
        "api_key": os.getenv("AZURE_OPENAI_API_KEY_3"),
        "deployment": os.getenv("AZURE_OPENAI_DEPLOYMENT_3"),
        "api_version": os.getenv("AZURE_OPENAI_API_VERSION")
    }
]

# MSSQL configuration
server = os.getenv("SQL_SERVER")
database = os.getenv("SQL_DATABASE")
username = os.getenv("SQL_USERNAME")
password = os.getenv("SQL_PASSWORD")
SQL_TABLE_PARTLIST = "dbo.partlist_master"

#def main(mytimer: func.TimerRequest) -> None:
      
# Timing variables
start_time = time.time()
total_processed = 0
failed_rows = 0
batch_size = 1000

try:
    # Initialize Azure OpenAI client
    cfg = openai_configs[0]
    client = AzureOpenAI(
        azure_endpoint=cfg["endpoint"],
        api_key=cfg["api_key"],
        api_version=cfg["api_version"]
    )
    deployment_name = cfg["deployment"]

    conn = pyodbc.connect(
        'DRIVER={ODBC Driver 17 for SQL Server};'
        f'SERVER={server};'
        f'DATABASE={database};'
        f'UID={username};'
        f'PWD={password}'
    )
    cursor = conn.cursor()
    print("connected")
    while True:

        query = f"""
            SELECT TOP {batch_size} MasterId, Mn_code, Dsc, ManufacturerName, CategoryName
            FROM {SQL_TABLE_PARTLIST}
            WHERE CategoryName IS NULL
            ORDER BY MasterId
        """
        df = pd.read_sql(query, conn)
        if df is None or df.empty:
                logger.info("No more products to process or error occurred.")
                break
        
        logger.info(f"Fetched {len(df)} rows from the database")


        for _, row in df.iterrows():
            loop_start_time = time.time()
            Mn_code = row['Mn_code']
            description = row['Dsc']
            manufacturer_name = row['ManufacturerName']
            master_id = row['MasterId']

            try:
                    
                logger.info(f"Processing MasterId {master_id}: Mn_code={Mn_code}, ManufacturerName={manufacturer_name}")

                prompt = f"""
                    You are an expert in categorizing electronic components into a hierarchical structure with big categories 
                    (e.g., Passive Components, Sensors), middle categories (e.g., Fuses, Industrial Sensors), and subcategories (e.g., Ceramic Fuses, Motion & Position Sensors). 
                    Given the following product information:
                    - Part Number: {Mn_code}
                    - Manufacturer: {manufacturer_name}
                    - Description: {description}

                    Your task is to determine the subcategory by:
                    1. Inferring the product type based on the part number and manufacturer, as if searching online product catalogs (e.g., DigiKey, Mouser, Schurter.com).
                    2. Using the description (if available) to validate or refine the category.
                    3. Returning only the subcategory name.
                    Avoid general terms like "Electronic Components" or "Sensors". 
                    If the part number and manufacturer don’t match a known subcategory and the description is empty or unclear, return "Unknown". 
                    Provide only the subcategory name.
                """
                response = client.chat.completions.create(
                        model=deployment_name,
                        messages=[
                            {"role": "system", "content": "You are an expert in product categorization."},
                            {"role": "user", "content": prompt}
                        ],
                        max_tokens=50,
                    )
            
                category = response.choices[0].message.content.strip() or "Unknown"

            

                cursor.execute(f"""
                        UPDATE {SQL_TABLE_PARTLIST}
                        SET CategoryName = ?
                        WHERE MasterId = ?
                    """, (category, master_id))
                conn.commit()

                total_processed += 1                
                logger.info(f"Updated MasterId {master_id}: CategoryName set to {category}")
                logger.info(f"Processed row {total_processed} in {time.time() - loop_start_time:.2f} seconds")

                time.sleep(0.1)
            except Exception as row_err:
                logger.error(f"Failed to process MasterId {master_id}: {row_err}")
                failed_rows += 1
            
            loop_time = time.time() - loop_start_time
            logger.info(f"Processed row {total_processed} in {loop_time:.2f} seconds")

    logger.info(f"Completed batch. Total processed: {total_processed}")
    time.sleep(1)
except Exception as e:
    logger.error(f"Critical error in main function: {e}")

finally:
    if 'cursor' in locals():
        cursor.close()
    if 'conn' in locals():
        conn.close()
            

    total_time = time.time() - start_time
    logger.info(f"Processing complete. Total products processed: {total_processed}, Failed: {failed_rows}")
    logger.info(f"Total time: {total_time:.2f} seconds")
    logger.info(f"Average time per product: {total_time / total_processed if total_processed > 0 else 0:.2f} seconds")