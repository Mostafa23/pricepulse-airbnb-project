import os
import pandas as pd

def merge_csvs():
    """Merges all 20 CSV files into a single city_data.csv file."""
    print("Starting the merge process...")
    data_dir = os.path.join(os.getcwd(), 'data', 'Raw_Historical')
    
    # Get all CSVs
    csv_files = [f for f in os.listdir(data_dir) if f.endswith('.csv')]
    
    if not csv_files:
        print(f"No raw CSV files found in {data_dir} to merge.")
        return False
        
    all_dataframes = []
    for file in csv_files:
        file_path = os.path.join(data_dir, file)
        df = pd.read_csv(file_path)
        
        # Extract city and day_type from filename (e.g., amsterdam_weekdays.csv)
        parts = file.replace('.csv', '').split('_')
        if len(parts) >= 2:
            city = parts[0]
            day_type = parts[1]
            df['city'] = city
            df['day_type'] = day_type
            
        all_dataframes.append(df)
        
    # Combine everything
    merged_df = pd.concat(all_dataframes, ignore_index=True)
    
    # Drop the annoying 'Unnamed: 0' column if it exists
    if 'Unnamed: 0' in merged_df.columns:
        merged_df = merged_df.drop(columns=['Unnamed: 0'])
        
    # Save the merged CSV locally in Processed_Data
    out_dir = os.path.join(os.getcwd(), 'data', 'Processed_Data')
    os.makedirs(out_dir, exist_ok=True)
    combined_csv_path = os.path.join(out_dir, 'city_data.csv')
    merged_df.to_csv(combined_csv_path, index=False)
    print(f"Successfully combined {len(csv_files)} files into {combined_csv_path}")
    return True

if __name__ == "__main__":
    merge_csvs()
