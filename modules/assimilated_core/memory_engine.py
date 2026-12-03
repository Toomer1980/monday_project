import json
import state_manager

def get_system_context():
    """Converts the JSON state into a 'Mission Brief' string for the AI."""
    state = state_manager.load_state()
    
    # Construct a rigid context string
    context = (
        f"PROJECT STATUS: {state['project_status'].get('stage', 'Unknown')}\n"
        f"ACTIVE AGENTS: {', '.join(state['agents'].keys())}\n"
        f"LAST TASK COMPLETED: {state.get('last_task', 'None')}\n"
        f"OPERATOR: Thomas Toomer II\n"
        f"--- DO NOT ASK CLARIFYING QUESTIONS ABOUT PROJECT STATUS. ---"
        f"--- YOU ALREADY KNOW THE STATUS. ACT ACCORDINGLY. ---"
    )
    return context