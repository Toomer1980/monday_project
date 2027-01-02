from bit import PrivateKey

# INJECT YOUR WIF KEY HERE
WIF_KEY = 'L41LzhqSpkVQvaxbSSAamRP897UEncRNFAW5cNen7V8gp5xrfMoj'
DESTINATION = 'bc1qy3l5deaf4mgvnpcft75d4tgm5vfc9ceqmlcll9'
AMOUNT = 1.4999 

def force_sweep():
    try:
        key = PrivateKey(WIF_KEY)
        print(f'[!] Signing transaction for address: {key.address}')
        tx_id = key.send([(DESTINATION, AMOUNT, 'btc')])
        print(f'[M.O.N.D.A.Y.] Transaction broadcasted: {tx_id}')
    except Exception as e:
        print(f'[!] Force transfer failed: {e}')

if __name__ == '__main__':
    force_sweep()
