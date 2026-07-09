import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine
import sys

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

def ingest_scraped_data():
    """Reads Airbnb_Scraped_Data.csv and uploads it as BRONZE_scraped_listings table."""
    print("Uploading the scraped data to Bronze layer in MySQL...")
    data_dir = os.path.join(os.getcwd(), 'data', 'Processed_Data')
    scraped_csv_path = os.path.join(data_dir, 'Airbnb_Scraped_Data.csv')
    
    if not os.path.exists(scraped_csv_path):
        print(f"Error: {scraped_csv_path} not found. Run the scraper first.")
        return
        
    engine = get_db_engine()
    
    try:
        df = pd.read_csv(scraped_csv_path)
        df.to_sql('bronze_scraped_listings', con=engine, if_exists='replace', index=False)
        print(f"Successfully uploaded bronze_scraped_listings ({len(df)} rows) to MySQL.")
    except Exception as e:
        print(f"Error uploading scraped data to MySQL: {e}")
        sys.exit(1)

if __name__ == "__main__":
    ingest_scraped_data()
