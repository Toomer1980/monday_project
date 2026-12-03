import state_manager, ollama, sys
state = state_manager.load_state()
intel = state.get('agents', {}).get('IntelAnalyst', {}).get('insight', 'No analysis yet.')
user_query = ' '.join(sys.argv[1:])
prompt = f"Context: {intel}. User says: {user_query}. Answer as FRIDAY."
print(ollama.chat(model='llama3', messages=[{'role': 'user', 'content': prompt}])['message']['content'])
