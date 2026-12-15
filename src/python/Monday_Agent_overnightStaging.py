import context_loader
import state_manager

# 1. Initialize Awareness (The Bootstrap)
awareness = context_loader.bootstrap_agent_context("Monday")
print(awareness)

# 2. Your Agent Logic
def run_monday_tasks():
    # Perform your tasks...
    
    # 3. Update the state
    state_manager.update_agent_status("Monday", {
        "status": "Active",
        "last_task": "System Integration"
    })

if __name__ == "__main__":
    run_monday_tasks()