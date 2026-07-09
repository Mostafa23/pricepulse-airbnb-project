import os
import subprocess
import argparse
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

def get_db_engine():
    load_dotenv(os.path.join(os.getcwd(), '.env'))
    DB_USER = os.getenv('DB_USER')
    DB_PASSWORD = os.getenv('DB_PASSWORD')
    DB_HOST = os.getenv('DB_HOST')
    DB_PORT = os.getenv('DB_PORT', '3306')
    DB_NAME = os.getenv('DB_NAME')
    connection_string = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    return create_engine(connection_string)

def run_script(script_path):
    print(f"\nRunning {script_path}...")
    result = subprocess.run(["python", script_path], capture_output=False)
    if result.returncode != 0:
        print(f"Error running {script_path}. Exiting pipeline.")
        exit(1)

def run_sql_script(sql_path):
    print(f"\nExecuting SQL Script: {sql_path}...")
    engine = get_db_engine()
    
    with open(sql_path, 'r', encoding='utf-8') as f:
        sql_content = f.read()

    # Split script by ;
    statements = sql_content.split(';')
    
    with engine.begin() as conn:
        for statement in statements:
            if statement.strip():
                try:
                    conn.execute(text(statement.strip()))
                except Exception as e:
                    print(f"Error executing statement:\n{statement}\n\n{e}")
                    exit(1)
                    
    print(f"Successfully executed {sql_path}")

def main():
    parser = argparse.ArgumentParser(description="Run the Airbnb Data Warehouse Pipeline.")
    parser.add_argument("--scrape", action="store_true", help="Run the Selenium web scraper before processing.")
    args = parser.parse_args()

    # Run the merge script first
    run_script(os.path.join("Python Scripts", "01_historical_data_merger.py"))
    
    # Run the ingestion script (uploads city_data.csv)
    run_script(os.path.join("Python Scripts", "02_historical_data_ingestion.py"))

    # 2. Web Scraping (Optional)
    if args.scrape:
        run_script(os.path.join("Python Scripts", "03_airbnb_web_scraper.py"))
    else:
        print("\nSkipping Web Scraping (use --scrape flag to run it).")
        # Check if we have previously scraped data cached locally
        scraped_file = os.path.join("data", "Processed_Data", "Airbnb_Scraped_Data.csv")
        ingest_script = os.path.join("Python Scripts", "04_scraped_data_ingestion.py")
        if os.path.exists(scraped_file):
            print(f"Found previously saved scraped data ({scraped_file}). Ingesting it directly...")
            run_script(ingest_script)
        else:
            print("No cached scraped data found. The live Fact table will remain empty.")

    # Run Silver and Gold SQL scripts
    run_sql_script(os.path.join("SQL Scripts", "3-Silver_layer.sql"))
    run_sql_script(os.path.join("SQL Scripts", "4-Gold_layer.sql"))

    print("\n" + "="*50)
    print("PIPELINE COMPLETED SUCCESSFULLY!")
    print("Your Gold Layer Star Schema is ready for Power BI.")
    print("="*50 + "\n")

if __name__ == "__main__":
    main()
