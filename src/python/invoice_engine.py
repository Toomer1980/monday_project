import datetime
import os

def generate_invoice(client_name, service_type, amount):
    # Ensure the directory exists internally
    path = "C:/Users/toome/Desktop/SovereignCore/Invoices/"
    if not os.path.exists(path):
        os.makedirs(path)
        
    invoice_id = f"SOV-{datetime.datetime.now().strftime('%Y%m%d')}-{client_name[:3].upper()}"
    content = f"SOVEREIGN CORE CONSULTANCY\nEIN: 82-4737196\nID: {invoice_id}\nCLIENT: {client_name}\nSERVICE: {service_type} (5D Mapping)\nTOTAL: ${amount}\n\nPAYMENT: BTC / USD"
    
    file_path = os.path.join(path, f"{invoice_id}.txt")
    with open(file_path, "w") as f:
        f.write(content)
    print(f"[+] INVOICE {invoice_id} SECURED AT {file_path}")

if __name__ == "__main__":
    generate_invoice("Alpha_Client", "Metaphysical Audit", 500)
