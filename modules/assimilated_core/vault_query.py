import chromadb
import time

def query_vault(query_text):
    # Connect to the existing vault
    chroma_client = chromadb.PersistentClient(path="./monday_vault")
    collection = chroma_client.get_collection(name="portfolio_data")

    print(f"[{time.ctime()}] [QUERY] Searching for: '{query_text}'...")
    
    # Perform the similarity search
    results = collection.query(
        query_texts=[query_text],
        n_results=2  # Returns the 2 closest matches
    )

    # Display results
    print(f"\n--- Search Results ---")
    if results['documents']:
        for i, doc in enumerate(results['documents'][0]):
            print(f"Result {i+1}: {doc}")
            print(f"ID: {results['ids'][0][i]}")
    else:
        print("No matches found.")

if __name__ == '__main__':
    # You can change this to search for anything, e.g., "Cold Storage"
    query_vault("Cold Storage")