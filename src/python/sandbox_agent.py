import urllib.request
import json

# Fetch external asset prices using urllib.request.urlopen()
url = "https://api.coinbase.com/v2/prices/BTC-USD/spot"
response = urllib.request.urlopen(url)
data = response.read().decode('utf-8')

# Parse the JSON payload: parsed_json['data']['amount']
parsed_json = json.loads(data)

# Open 'C:\\Users\\toome\\Desktop\\SovereignCore\\local_pulse.log' in append mode ('a')
with open(r"C:\Users\toome\Desktop\SovereignCore\local_pulse.log", "a") as file:
    # Write a timestamp followed by '- [Clocked Pulse] BTC Spot: $' and the value
    file.write(f"{datetime.now()} - [{parsed_json['data']['amount']}] BTC Spot: ${parsed_json['data']['amount']} \n")