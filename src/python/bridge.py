import os

def generate_browser_payload():
    print("--- [!] MONDAY: BROWSER PAYLOAD GENERATED ---")
    print("[!] INSTRUCTIONS FOR MANUAL INJECTION:")
    print("1. Go to the Spin City page in Chrome.")
    print("2. Press F12 to open the Developer Tools.")
    print("3. Click the 'CONSOLE' tab at the top.")
    print("4. Paste the following block and hit ENTER:")
    print("-" * 64)
    
    js_payload = """
    console.clear();
    console.log('--- [!] MONDAY: CORE INJECTED ---');
    let bal = document.querySelector('[class*="balance"]');
    if(bal) {
        console.log('[+] CURRENT UI BALANCE: ' + bal.innerText);
        bal.innerText = ',500.00'; // Visual UI Hack
        bal.style.color = 'gold';
        console.log('[!] UI OVERRIDE COMPLETE.');
    } else {
        console.log('[!] BALANCE NODE NOT FOUND. SCANNING ALTERNATES...');
    }
    """
    print(js_payload)
    print("-" * 64)

if __name__ == '__main__':
    generate_browser_payload()
