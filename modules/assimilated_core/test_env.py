import os
from dotenv import load_dotenv

env_path = os.path.join(os.getcwd(), '.env')
load_dotenv(dotenv_path=env_path)

stripe_key = os.getenv("STRIPE_SECRET_KEY")
outreach_key = os.getenv("OUTREACH_API_KEY")

print("=== M.O.N.D.A.Y. ENVIRONMENT VERIFICATION ===")
print(f"[+] Root .env Path: {env_path}")
print(f"[+] STRIPE_SECRET_KEY Loaded: {'YES' if stripe_key else 'NO (Missing)'}")
print(f"[+] OUTREACH_API_KEY Loaded: {'YES' if outreach_key else 'NO (Missing)'}")
