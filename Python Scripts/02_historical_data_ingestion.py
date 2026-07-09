import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

def get_db_engine():
    """Get the database connection."""
    load_dotenv(os.path.join(os.getcwd(), '.env'))
    DB_USER = os.getenv('DB_USER')
    DB_PASSWORD = os.getenv('DB_PASSWORD')
    DB_HOST = os.getenv('DB_HOST')
    DB_PORT = os.getenv('DB_PORT', '3306')
    DB_NAME = os.getenv('DB_NAME')
    connection_string = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    return create_engine(connection_string)

def ingest_to_bronze():
    """Reads city_data.csv and uploads it as a single BRONZE_raw_listings table."""
    print("Uploading the merged city_data.csv to Bronze layer in MySQL...")
    data_dir = os.path.join(os.getcwd(), 'data', 'Processed_Data')
    combined_csv_path = os.path.join(data_dir, 'city_data.csv')
    
    if not os.path.exists(combined_csv_path):
        print(f"city_data.csv not found! Running merge script first...")
        import subprocess
        merge_script = os.path.join("Python Scripts", "01_historical_data_merger.py")
        subprocess.run(["python", merge_script])
        
    # Check again in case the merge script failed
    if not os.path.exists(combined_csv_path):
        print(f"Error: {combined_csv_path} still not found. Check raw CSVs.")
        return
        
    engine = get_db_engine()
    
    try:
        df = pd.read_csv(combined_csv_path)
        df.to_sql('bronze_raw_listings', con=engine, if_exists='replace', index=False)
        print(f"Successfully uploaded bronze_raw_listings ({len(df)} rows) to MySQL.")
    except Exception as e:
        print(f"Error uploading to MySQL: {e}")
        import sys
        sys.exit(1)

if __name__ == "__main__":
    ingest_to_bronze()
