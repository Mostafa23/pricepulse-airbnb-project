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

def ingest_20_tables():
    """Uploads the 20 raw CSV files into MySQL as 20 separate tables."""
    print("Uploading 20 raw CSV files to MySQL as separate tables...")
    engine = get_db_engine()
    
    data_dir = os.path.join(os.getcwd(), 'data', 'Raw_Historical')
    csv_files = [f for f in os.listdir(data_dir) if f.endswith('.csv')]
    
    if not csv_files:
        print(f"No individual CSV files found in {data_dir}.")
        return
        
    for file in csv_files:
        table_name = file.replace('.csv', '')
        file_path = os.path.join(data_dir, file)
        
        try:
            df = pd.read_csv(file_path)
            # Push table to MySQL
            df.to_sql(table_name, con=engine, if_exists='replace', index=False)
            print(f"Successfully uploaded {file} to table: {table_name}")
        except Exception as e:
            print(f"Error uploading {file}: {e}")
            import sys
            sys.exit(1)

if __name__ == "__main__":
    ingest_20_tables()
