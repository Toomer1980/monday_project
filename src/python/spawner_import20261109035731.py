import asyncio
import uuid
import time
import state_manager
from ollama import AsyncClient

async def deploy_ephemeral_agent(task_prompt, agent_type="Recon"):
    client = AsyncClient(host='http://127.0.0.1:11434')
    agent_id = f"{agent_type}_{str(uuid.uuid4())[:4].upper()}"
    print(f"[*] SPAWNER: Instantiating {agent_id} for isolated execution...")
    
    # Broadcast spawning event to the HUD
    state_manager.update_agent_status("Spawner", {
        "status": "ACTIVE_SPAWN", 
        "live_agent": agent_id, 
        "task_queue": "1"
    })
    
    try:
        response = await client.chat(model='llama3', messages=[
            {'role': 'system', 'content': f'You are {agent_id}, a temporary, highly specialized {agent_type} construct. Execute this task strictly and return ONLY the data.'},
            {'role': 'user', 'content': task_prompt}
        ])
        result = response['message']['content']
        print(f"[+] SPAWNER: {agent_id} Execution Complete. Dissolving back into the cluster.")
        return result
    except Exception as e:
        return f"Execution Error: {e}"
    finally:
        # Clear the spawner state from the HUD
        state_manager.update_agent_status("Spawner", {
            "status": "STANDBY", 
            "live_agent": "NONE", 
            "task_queue": "0"
        })
