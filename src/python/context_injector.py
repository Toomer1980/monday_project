import os
import json
import urllib.request
import sys

CORE_DIR = r"C:\Users\toome\Desktop\SovereignCore"
MANIFEST_PATH = os.path.join(CORE_DIR, "core_manifest.json")
OLLAMA_URL = "http://localhost:11434/api/generate"

# --- PRECISION ALLOCATION BOUNDARIES ---
MAX_FILE_CHARS = 1500           # Sharp ceiling to capture only vital metrics per file
TOTAL_CONTEXT_CEILING = 12000   # Lower safe limit (~3k tokens) to match standard local VRAM layouts
MODEL_TARGET = MODEL_TARGET = "qwen2.5:0.5b"

def gather_local_context():
    """Compiles only high-priority local configuration structures safely."""
    if not os.path.exists(MANIFEST_PATH):
        print("[!] Core manifest missing. Re-index via HUD first.")
        return None

    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    compiled_context = "=== SYSTEM CORE LOCAL DATA CONTEXT ===\n"
    data_files_read = 0
    current_total_chars = 0

    # Whitelist approach for core structures, ignoring large logs or noisy dependencies
    high_priority_keywords = {"sys_pulse", "config", "manifest", "setting", "hud", "env", "prophet"}

    for file_info in manifest["files"]:
        rel_path = file_info["relative_path"]
        
        if rel_path.endswith(('.json', '.yaml', '.txt')) and "friday_env" not in rel_path:
            # Focus context strictly on configuration assets matching our priority profiles
            if not any(kw in rel_path.lower() for kw in high_priority_keywords):
                continue
                
            full_path = os.path.join(CORE_DIR, rel_path)
            try:
                with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read().strip()
                
                if content:
                    # Clip content immediately to prevent heavy token walls
                    if len(content) > MAX_FILE_CHARS:
                        content = content[:MAX_FILE_CHARS] + "\n[... Content Clipped to maintain VRAM limits ...]"
                    
                    payload_chunk = f"\nFILE: {rel_path}\nCONTENT:\n{content}\n" + ("-" * 30) + "\n"
                    
                    if current_total_chars + len(payload_chunk) > TOTAL_CONTEXT_CEILING:
                        break
                        
                    compiled_context += payload_chunk
                    current_total_chars += len(payload_chunk)
                    data_files_read += 1
            except Exception:
                continue

    print(f"[✓] Compiled micro-context loop from {data_files_read} primary profiles (~{current_total_chars} chars).")
    return compiled_context

def query_ollama_with_context(user_prompt):
    """Dispatches a highly structured, instruction-fortified packet to the model."""
    context = gather_local_context()
    if not context:
        return

    # A more aggressive prompt structure forces micro-models to behave and analyze rather than repeat
    instructional_payload = (
        f"{context}\n\n"
        f"[SYSTEM INSTRUCTION]: You are the Sovereign Core AI. Analyze the files provided in the context blocks above. "
        f"Do not repeat the file contents or code. Provide a direct, 3-bullet summary answering the user command.\n\n"
        f"USER COMMAND: {user_prompt}\n\n"
        f"EXECUTIVE SUMMARY:"
    )
    
    print(f"[...] Transmitting structured packet to local model '{MODEL_TARGET}'...")
    
    payload = {
        "model": MODEL_TARGET,
        "prompt": instructional_payload,
        "stream": False,
        "options": {
            "num_ctx": 4096,
            "temperature": 0.1   # Lower temperature heavily reduces model hallucination/looping
        }
    }

    try:
        encoded_data = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        req = urllib.request.Request(
            OLLAMA_URL,
            data=encoded_data,
            headers={
                'Content-Type': 'application/json; charset=utf-8',
                'User-Agent': 'SovereignCoreHUD-Engine'
            }
        )
        with urllib.request.urlopen(req) as response:
            res_data = json.loads(response.read().decode('utf-8'))
            print("\n=== SYSTEM CORE MODEL RESPONSE ===")
            print(res_data.get("response", "No response text returned.").strip())
            print("==================================")
    except Exception as e:
        print(f"[!] Connection to local Ollama instance failed: {e}")
        try:
            err_body = e.read().decode('utf-8')
            print(f"[*] Engine Stack Trace: {err_body}")
        except Exception:
            pass
    except Exception as e:
        print(f"[!] Connection to local Ollama instance failed: {e}")

if __name__ == "__main__":
    # Dynamically read input passed downstream from the analyze_state.py runtime HUD loop
    user_args = sys.stdin.read().strip()
    prompt = user_args if user_args else "Summarize our current local infrastructure state based on config files."
    query_ollama_with_context(prompt)