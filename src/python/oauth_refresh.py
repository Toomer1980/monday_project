import os
import requests
import base64
from dotenv import load_dotenv

ENV_PATH = r"C:\Users\toome\Desktop\SovereignCore\.env"

def refresh_tokens():
    load_dotenv(ENV_PATH)
    client_id = os.getenv("OUTREACH_CLIENT_ID")
    client_secret = os.getenv("OUTREACH_CLIENT_SECRET")
    refresh_token = os.getenv("OUTREACH_REFRESH_TOKEN")
    redirect_uri = os.getenv("OUTREACH_REDIRECT_URI")

    if not all([client_id, client_secret, refresh_token, redirect_uri]):
        print("[ERROR] Missing required OAuth variables in .env")
        return

    token_url = "https://api.outreach.io/oauth/token"
    auth_bytes = f"{client_id}:{client_secret}".encode("ascii")
    auth_header = f"Basic {base64.b64encode(auth_bytes).decode('ascii')}"

    headers = {
        "Authorization": auth_header,
        "Content-Type": "application/x-www-form-urlencoded"
    }

    body = {
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
        "redirect_uri": redirect_uri
    }

    try:
        response = requests.post(token_url, headers=headers, data=body, timeout=15)
        if response.status_code == 200:
            data = response.json()
            new_access = data.get("access_token")
            new_refresh = data.get("refresh_token", refresh_token)

            env_dict = {}
            if os.path.exists(ENV_PATH):
                with open(ENV_PATH, "r") as f:
                    for line in f:
                        if "=" in line:
                            k, v = line.strip().split("=", 1)
                            env_dict[k] = v

            env_dict["OUTREACH_API_KEY"] = new_access
            env_dict["OUTREACH_REFRESH_TOKEN"] = new_refresh

            with open(ENV_PATH, "w") as f:
                for k, v in env_dict.items():
                    f.write(f"{k}={v}\n")

            print("[SUCCESS] Outreach access token updated successfully.")
        else:
            print(f"[ERROR] Token refresh failed: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"[ERROR] Request failed: {e}")

if __name__ == "__main__":
    refresh_tokens()
