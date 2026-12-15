import json
import os

BASE_DIR = r"C:\Users\toome\Desktop\SovereignCore"
CONFIG_PATH = os.path.join(BASE_DIR, "tax_reserve_config.json")

def calculate_optimal_pricing(base_cost: float) -> dict:
    # 36% tax & reserve buffer enforcement
    tax_buffer = base_cost * 0.36
    target_margin = 2.50 # 250% markup for elite digital infrastructure
    recommended_price = (base_cost + tax_buffer) * target_margin
    
    pricing_data = {
        "BaseCost": base_cost,
        "TaxReserveAllocation": tax_buffer,
        "RecommendedClientPrice": round(recommended_price, 2),
        "NetProfitMargin": "64%"
    }
    return pricing_data

if __name__ == "__main__":
    print("[M.O.N.D.A.Y.] Pricing engine calibrated for maximum net yield.")
