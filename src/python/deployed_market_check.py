import urllib.request, json, datetime

# Fetch text from the API endpoint
url = "https://api.coinbase.com/v2/prices/BTC-USD/spot"
response = urllib.request.urlopen(url)
text_data = response.read().decode('utf-8')

# Parse the JSON data and extract the price
data = json.loads(text_data)
price = data['data']['amount']

# Open 'C:\\Users\\toome\\Desktop\\SovereignCore\\local_pulse.log' in append mode ('a')
with open(r"C:\Users\toome\Desktop\SovereignCore\local_pulse.log", "a") as file:
    # Write a timestamp followed by ' - BTC Price: $' and the extracted value
    file.write(f"{datetime.datetime.now()} - {price} BTC Price: ${price}\n")