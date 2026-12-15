import state_manager

def trigger_sync_all():
    """Example Master Action: Simultaneously syncs all agents to 'Busy'."""
    print("[MASTER ACTION] Synchronizing all agents...")
    
    # Update Monday
    state_manager.update_agent_status("Monday", {
        "status": "Synchronizing",
        "active_model": "System-Logic-v1"
    })
    
    # Update Ollama
    state_manager.update_agent_status("Ollama", {
        "status": "Synchronizing",
        "active_model": "Llama-3-8b"
    })
    
    print("[MASTER ACTION] Synchronization complete.")

def trigger_emergency_shutdown():
    """Example Master Action: Shuts down all agents."""
    state_manager.update_agent_status("Monday", {"status": "OFFLINE"})
    state_manager.update_agent_status("Ollama", {"status": "OFFLINE"})
    print("[MASTER ACTION] System shutdown initiated.")