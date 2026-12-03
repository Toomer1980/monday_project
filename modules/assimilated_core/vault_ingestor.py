import time
import os
import pandas as pd
import chromadb

def ingest_portfolio(csv_path):
    if not os.path.exists(csv_path):
        print(f"[{time.ctime()}] [ERROR] File {csv_path} not found.")
        return

    chroma_client = chromadb.PersistentClient(path="./monday_vault")
    collection = chroma_client.get_or_create_collection(name="portfolio_data")
    
    print(f"[{time.ctime()}] [INGEST] Reading local asset data from {csv_path}...")
    df = pd.read_csv(csv_path)
    
    documents = []
    ids = []
    for index, row in df.iterrows():
        chunk = ", ".join([f"{col}: {val}" for col, val in row.items()])
        documents.append(chunk)
        ids.append(f"asset_record_{index}")
        
    print(f"[{time.ctime()}] [ENCRYPT] Vectorizing {len(documents)} records into local memory...")
    collection.add(documents=documents, ids=ids)
    print(f"[{time.ctime()}] [SUCCESS] Portfolio assimilated into offline Vault.")

if __name__ == '__main__':
    ingest_portfolio('my_assets.csv')
