import requests

def consultar_en_vivo():
    url = "https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Content-Type": "application/json"
    }
    payload = {
        "fiat": "VES",
        "page": 1,
        "rows": 10,
        "tradeType": "BUY",
        "asset": "USDT",
        "countries": [],
        "proMerchantAds": False,
        "shieldMerchantAds": False,
        "payTypes": ["PagoMovil"]
    }
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=10)
        print("Status Code:", resp.status_code)
        data = resp.json().get("data", [])
        print(f"Total de anuncios en vivo recuperados: {len(data)}")
        for i, item in enumerate(data[:5]):
            adv = item.get("adv", {})
            user = item.get("advertiser", {})
            print(f"{i+1}. {user.get('nickName')} -> Tasa: {adv.get('price')} Bs | Disp: {adv.get('tradableQuantity')} USDT | Min-Max: {adv.get('minSingleTransAmount')} a {adv.get('maxSingleTransAmount')} Bs")
        return data
    except Exception as e:
        print("Error al consultar Binance P2P:", e)
        return []

if __name__ == "__main__":
    consultar_en_vivo()
