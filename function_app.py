import azure.functions as func
import pyodbc
import pandas as pd
from openai import AzureOpenAI
import time
import logging
import os
from dotenv import load_dotenv
import re


load_dotenv()

# MSSQL configuration
server = os.getenv("SQL_SERVER")
database = os.getenv("SQL_DATABASE")
username = os.getenv("SQL_USERNAME")
password = os.getenv("SQL_PASSWORD")

ApiKey = os.getenv("AZURE_OPENAI_API_KEY")
Endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
Deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT")
version = os.getenv("AZURE_OPENAI_API_VERSION")

app = func.FunctionApp()

def is_invalid_description(description, manufacturer_name):
    if not description:
        return True

    desc = description.strip().lower()
    if len(desc) < 5:
        return True

    if manufacturer_name and desc == manufacturer_name.strip().lower():
        return True

    generic_phrases = ["no description", "n/a", "unknown", "none", "tbd", "product"]
    if any(phrase in desc for phrase in generic_phrases):
        return True

    if re.match(r"^(.)\1+$", desc):
        return True

    if re.match(r"^\d{6,}$", desc):
        return True

    if re.fullmatch(r"[a-z0-9\-_/\.]+", desc) and len(desc) < 15:
        return True

    return False

@app.timer_trigger(schedule="0 */1 * * * *", arg_name="myTimer1", run_on_startup=True)
def categorize_partlist1(myTimer1: func.TimerRequest) -> None:
    process_table("dbo.partlist_master1")

@app.timer_trigger(schedule="0 */1 * * * *", arg_name="myTimer2", run_on_startup=True)
def categorize_partlist2(myTimer2: func.TimerRequest) -> None:
    process_table("dbo.partlist_master2")

@app.timer_trigger(schedule="0 */1 * * * *", arg_name="myTimer3", run_on_startup=True)
def categorize_partlist3(myTimer3: func.TimerRequest) -> None:
    process_table("dbo.partlist_master3")

@app.timer_trigger(schedule="0 */1 * * * *", arg_name="myTimer4", run_on_startup=True)
def categorize_partlist4(myTimer4: func.TimerRequest) -> None:
    process_table("dbo.partlist_master4")

@app.timer_trigger(schedule="0 */1 * * * *", arg_name="myTimer5", run_on_startup=True)
def categorize_partlist5(myTimer5: func.TimerRequest) -> None:
    process_table("dbo.partlist_master5")

@app.timer_trigger(schedule="0 */1 * * * *", arg_name="myTimer6", run_on_startup=True)
def categorize_partlist6(myTimer6: func.TimerRequest) -> None:
    process_table("dbo.partlist_master6")

@app.timer_trigger(schedule="0 */1 * * * *", arg_name="myTimer7", run_on_startup=True)
def categorize_partlist7(myTimer7: func.TimerRequest) -> None:
    process_table("dbo.partlist_master7")

@app.timer_trigger(schedule="0 */1 * * * *", arg_name="myTimer8", run_on_startup=True)
def categorize_partlist8(myTimer8: func.TimerRequest) -> None:
    process_table("dbo.partlist_master8")

@app.timer_trigger(schedule="0 */1 * * * *", arg_name="myTimer9", run_on_startup=True)
def categorize_partlist9(myTimer9: func.TimerRequest) -> None:
    process_table("dbo.partlist_master9")

@app.timer_trigger(schedule="0 */1 * * * *", arg_name="myTimer10", run_on_startup=True)
def categorize_partlist10(myTimer10: func.TimerRequest) -> None:
    process_table("dbo.partlist_master10")

def process_table(table_name):
    start_time = time.time()
    total_processed = 0
    failed_rows = 0
    batch_size = 1000

    try:
        # Initialize Azure OpenAI client
        client = AzureOpenAI(
            azure_endpoint= Endpoint,
            api_key=ApiKey,
            api_version= version
        )
        deployment_name = Deployment

        conn = pyodbc.connect(
            'DRIVER={ODBC Driver 17 for SQL Server};'
            f'SERVER={server};'
            f'DATABASE={database};'
            f'UID={username};'
            f'PWD={password}'
        )
        cursor = conn.cursor()

        while True:
            query = f"""
                    SELECT TOP {batch_size}
                        pm.MasterId, pm.Mn_code, pm.Dsc, pm.ManufacturerName
                    FROM {table_name} pm
                    INNER JOIN dbo.matched_ids m ON pm.MasterId = m.MasterId
                    WHERE pm.AI_category IS NULL
                    ORDER BY pm.MasterId;
            """
            df = pd.read_sql(query, conn)
            if df is None or df.empty:
                logging.info("No more products to process or error occurred.")
                break

            logging.info(f"Fetched {len(df)} rows from the database")

            for _, row in df.iterrows():
                loop_start_time = time.time()
                Mn_code = row['Mn_code']
                description = row['Dsc']
                manufacturer_name = row['ManufacturerName']
                master_id = row['MasterId']

                try:
                    new_description = description
                    logging.info(f"Processing MasterId {master_id}: Mn_code={Mn_code}, ManufacturerName={manufacturer_name}")
                    if is_invalid_description(description, manufacturer_name):
                        prompt_desc = f"""
                            You are an expert in electronic components.

                            Imagine you are searching trusted online catalogs like Digi-Key, Mouser, Arrow, or manufacturer websites to look up a product using:

                            - Part Number: {Mn_code}
                            - Manufacturer: {manufacturer_name or 'Unknown'}

                            Based on this, generate a concise and accurate product description (20–50 characters) that a buyer would understand.

                            Use your knowledge of electronic components and standard naming patterns. If the information appears insufficient or ambiguous, return: "No description available".

                            Only return the description, no explanations..
                        """

                        response_desc = client.chat.completions.create(
                            model = deployment_name,
                            messages=[
                                    {"role": "system", "content": "You are an expert in product descriptions."},
                                    {"role": "user", "content": prompt_desc}
                                ],
                                max_tokens=60
                        )
                        new_description = response_desc.choices[0].message.content.strip() or "No description available"
                        logging.info(f"Generated description for MasterId {master_id} : {new_description}")

                        cursor.execute(f"""
                                UPDATE {table_name}
                                SET Dsc = ?
                                WHERE MasterId = ?
                            """, (new_description, master_id))
                        conn.commit()
                                       
                    prompt_cat = f"""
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
                            {"role": "user", "content": prompt_cat}
                        ],
                        max_tokens=50,
                    )

                    category = response.choices[0].message.content.strip() or "Unknown"

                    cursor.execute(f"""
                            UPDATE {table_name}
                            SET AI_category = ?
                            WHERE MasterId = ?
                        """, (category, master_id))
                    conn.commit()

                    total_processed += 1
                    logging.info(f"Updated MasterId {master_id}: AI_category set to {category}")
                    logging.info(f"Processed row {total_processed} in {time.time() - loop_start_time:.2f} seconds")

                    time.sleep(0.1)

                except Exception as row_err:
                    logging.error(f"Failed to process MasterId {master_id}: {row_err}")
                    failed_rows += 1

        logging.info(f"Completed batch. Total processed: {total_processed}")

    except Exception as e:
        logging.error(f"Critical error in function: {e}")

    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass

        total_time = time.time() - start_time
        logging.info(f"Processing complete. Total products processed: {total_processed}, Failed: {failed_rows}")
        logging.info(f"Total time: {total_time:.2f} seconds")
        logging.info(f"Average time per product: {total_time / total_processed if total_processed > 0 else 0:.2f} seconds")
