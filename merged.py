import pandas as pd
from collections import Counter

files_and_columns = [
    ("Master.csv", "PART"),
    ("leocom.csv", "MPN"),
    ("Stock list 2025.06.15.csv", "p/n"),
    ("LEOCOM_Inventory_Feed.csv", "Part Number"),
    ("eCat_e14_Reseller_SG_Data_BI.txt", "ManPart"),
    ("chip1stop_20250618_Leocom.txt", "Mfr Part#")
]

all_values = []

for file, column in files_and_columns:
    try:
        if file == 'chip1stop_20250618_Leocom.txt':
            delimiter = '\t'
        elif file == 'eCat_e14_Reseller_SG_Data_BI.txt':
            delimiter = '|'
        else:
            delimiter = ','

        try:
            df = pd.read_csv(file, delimiter=delimiter, encoding='utf-8', on_bad_lines='skip')
        except UnicodeDecodeError:
            try:
                df = pd.read_csv(file, delimiter=delimiter, encoding='cp1252', on_bad_lines='skip')
            except UnicodeDecodeError:
                df = pd.read_csv(file, delimiter=delimiter, encoding='ISO-8859-1', on_bad_lines='skip')

        if column not in df.columns:
            print(f"Warning: Column '{column}' not found in file '{file}'")
            continue

        codes = df[column].dropna().astype(str).str.strip()
        all_values.extend(codes.tolist())
        print(f"Processed {file}: {len(codes)} values")
    except Exception as e:
        print(f"Error processing {file}: {e}")

# Count duplicates
value_counts = Counter(all_values)

total_values = len(all_values)
unique_values = len(set(all_values))
duplicate_count = total_values - unique_values

top_duplicates = value_counts.most_common(10)

print(f"\nTotal Mn_codei values read: {total_values}")
print(f"Unique Mn_codei values: {unique_values}")
print(f"Duplicate Mn_codei values removed: {duplicate_count}")

print("\nTop 10 most frequent duplicates:")
for code, count in top_duplicates:
    if count > 1:
        print(f"  {code}: {count} times")

# Save unique values
unique_codes = sorted(set(all_values))
output_df = pd.DataFrame(unique_codes, columns=["Mn_codei"])
output_df.to_csv("merged_mn_codei.csv", index=False)
print(f"\nSaved {len(output_df)} unique Mn_codei values to 'merged_mn_codei.csv'")
