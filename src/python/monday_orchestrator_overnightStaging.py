import state_manager, ollama, sys

def enterprise_routing(user_query):
    print('[*] Monday (Meta-Supervisor) analyzing directive...')
    
    # 1. Load System State
    state = state_manager.load_state()
    context = state.get('agents', {})
    
    # 2. Strategic Planning Phase
    system_prompt = "You are Monday, a Level-5 Enterprise Orchestrator. Analyze the user request and system state. Formulate a high-level, multi-agent execution plan. Do not just answer the question; act as the architect."
    
    try:
        response = ollama.chat(model='llama3', messages=[
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': f"System State: {context}. Directive: {user_query}"}
        ])
        print(f"\n[F.R.I.D.A.Y. Protocol Executed]\n{response['message']['content']}\n")
    except Exception as e:
        print(f"[!] Cognitive Engine Error: Ensure Ollama is running locally. ({e})")

if __name__ == '__main__':
    query = ' '.join(sys.argv[1:]) if len(sys.argv) > 1 else 'Run system diagnostics.'
    enterprise_routing(query)
