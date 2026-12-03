import threading
import cloud_bridge
import neural_vault
import voice_engine

def continuous_loop():
    while True:
        # 1. Cloud-Burst Check: Offload simulations if local load > 80%
        if cloud_bridge.check_load() > 0.8:
            cloud_bridge.initiate_burst()
        
        # 2. Risk Pattern Integration: Sync user feedback into Vault
        feedback = voice_engine.capture_intent()
        if feedback:
            neural_vault.update_risk_profile(feedback)
            
        # 3. Proactive Vocalization: Monday reports updates autonomously
        audit = cloud_bridge.get_latest_market_simulation()
        voice_engine.monday_speak(f"Market update: {audit}", voice_id='IE_WARM')

threading.Thread(target=continuous_loop, daemon=True).start()
