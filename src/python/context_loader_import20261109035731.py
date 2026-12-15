import state_manager

def bootstrap_agent_context(agent_name):
    """
    Called at the start of any script execution. 
    Loads the global state and provides the agent with 
    the status of its peers.
    """
    state = state_manager.load_state()
    
    # Extract current project status
    project_status = state.get("project_status", {})
    
    # Extract peer status
    agents = state.get("agents", {})
    
    # Construct an "Awareness Manifest"
    context = (
        f"--- SYSTEM AWARENESS MANIFEST ---\n"
        f"Agent: {agent_name}\n"
        f"Current Project Goal: {project_status.get('stage', 'Unknown')}\n"
        f"Peer Agents Status: {agents}\n"
        f"----------------------------------"
    )
    
    return context