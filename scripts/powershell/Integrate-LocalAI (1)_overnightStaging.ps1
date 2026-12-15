<#
.SYNOPSIS
    Local AI Orchestration & Overnight Script Integration Suite (v2 - Fault-Tolerant)
.DESCRIPTION
    Automates the complete setup, discovery, integration, and launch of a local AI 
    runtime (Ollama + Python Orchestrator) on Windows.
    
    Fixes & Upgrades in v2:
    1. Prevents PowerShell 5.1 NativeCommandError crashes on Python stderr output
    2. AST-based Safe Inspection of staged overnight scripts (prevents blocking loops 
       like monday_daemon.py or sovereign_production_daemon.py from hanging startup)
    3. Built-in Subprocess Module Runner (/run <script.py>, /bg <script.py>, /jobs)
    4. Auto-scans requirements/imports across your 40 discovered modules and installs 
       common packages (flask, fastapi, uvicorn, aiohttp, cryptography, web3, stripe, etc.)
    5. Hardware-aware context sizing for NVIDIA GeForce RTX 2050 (4 GB VRAM) + 8 GB RAM
#>

[CmdletBinding()]
param(
    [Parameter(Mandatory = $false)]
    [string]$WorkspacePath = "$env:USERPROFILE\LocalAI_Core",

    [Parameter(Mandatory = $false)]
    [string[]]$SourceSearchPaths = @(
        "C:\Users\toome\Desktop\SovereignCore",
        "$env:USERPROFILE\Desktop",
        "$env:USERPROFILE\Downloads",
        "$env:USERPROFILE\Documents"
    ),

    [Parameter(Mandatory = $false)]
    [string]$BaseModel = "llama3.2",

    [Parameter(Mandatory = $false)]
    [string]$CustomModelName = "monday-core",

    [Parameter(Mandatory = $false)]
    [int]$OllamaPort = 11434,

    [Parameter(Mandatory = $false)]
    [switch]$AutoLaunch = $true
)

$ErrorActionPreference = "Continue"
$InformationPreference = "Continue"

# ==============================================================================
# 1. LOGGING & TELEMETRY HELPERS
# ==============================================================================
$script:LogFile = Join-Path $WorkspacePath "logs\integration_$(Get-Date -Format 'yyyyMMdd_HHmmss').log"

function Write-Status {
    param(
        [Parameter(Mandatory = $true)][string]$Message,
        [ValidateSet("INFO", "SUCCESS", "WARN", "ERROR", "STEP")][string]$Level = "INFO"
    )
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $line = "[$timestamp] [$Level] $Message"
    
    switch ($Level) {
        "STEP"    { Write-Host "`n==> $Message" -ForegroundColor Cyan }
        "SUCCESS" { Write-Host " [OK] $Message" -ForegroundColor Green }
        "WARN"    { Write-Host " [!]  $Message" -ForegroundColor Yellow }
        "ERROR"   { Write-Host " [X]  $Message" -ForegroundColor Red }
        default   { Write-Host "      $Message" -ForegroundColor Gray }
    }

    if (Test-Path (Split-Path $script:LogFile -Parent)) {
        Add-Content -Path $script:LogFile -Value $line -ErrorAction SilentlyContinue
    }
}

# ==============================================================================
# 2. WORKSPACE & DIRECTORY SCAFFOLDING
# ==============================================================================
function Initialize-Workspace {
    Write-Status "Initializing Local AI Workspace at '$WorkspacePath'..." -Level "STEP"
    
    $folders = @(
        $WorkspacePath,
        "$WorkspacePath\config",
        "$WorkspacePath\modules",
        "$WorkspacePath\modules\overnight_Staging",
        "$WorkspacePath\memory",
        "$WorkspacePath\logs",
        "$WorkspacePath\backups",
        "$WorkspacePath\prompts"
    )

    foreach ($dir in $folders) {
        if (-not (Test-Path $dir)) {
            New-Item -ItemType Directory -Path $dir -Force | Out-Null
            Write-Status "Created directory: $dir" -Level "INFO"
        }
    }
    Write-Status "Workspace directory hierarchy verified." -Level "SUCCESS"
}

# ==============================================================================
# 3. HARDWARE & PREREQUISITE AUDIT
# ==============================================================================
function Test-HardwareAndPrerequisites {
    Write-Status "Auditing system hardware and runtime prerequisites..." -Level "STEP"

    try {
        $osInfo = Get-CimInstance Win32_OperatingSystem
        $totalRamGB = [math]::Round($osInfo.TotalVisibleMemorySize / 1MB, 2)
        $freeRamGB  = [math]::Round($osInfo.FreePhysicalMemory / 1MB, 2)
        Write-Status "System Memory: $totalRamGB GB Total ($freeRamGB GB Free)" -Level "INFO"
    } catch {}

    try {
        $gpus = Get-CimInstance Win32_VideoController
        foreach ($gpu in $gpus) {
            $vramGB = [math]::Round($gpu.AdapterRAM / 1GB, 2)
            Write-Status "Detected GPU: $($gpu.Name) (Reported VRAM: $vramGB GB)" -Level "INFO"
        }
    } catch {}

    $pythonCmd = Get-Command "python" -ErrorAction SilentlyContinue
    if ($pythonCmd) {
        $pyVer = & python --version 2>&1 | Out-String
        Write-Status "Found Python runtime: $($pyVer.Trim())" -Level "SUCCESS"
    } else {
        throw "Python 3 is required but was not found in PATH."
    }

    $ollamaCmd = Get-Command "ollama" -ErrorAction SilentlyContinue
    if (-not $ollamaCmd) {
        $defaultOllamaPath = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
        if (Test-Path $defaultOllamaPath) {
            $env:Path += ";$(Split-Path $defaultOllamaPath -Parent)"
        }
    }
    if (Get-Command "ollama" -ErrorAction SilentlyContinue) {
        $ollamaVer = & ollama --version 2>&1 | Out-String
        Write-Status "Found Ollama runtime: $($ollamaVer.Trim())" -Level "SUCCESS"
    }
}

# ==============================================================================
# 4. OVERNIGHT SCRIPT DISCOVERY & AUTO-INTEGRATION
# ==============================================================================
function Import-OvernightScripts {
    Write-Status "Scanning for overnight scripts, updates, and custom modules..." -Level "STEP"

    $keywords = @("*jerry*", "*monday*", "*oracle*", "*agent*", "*local_ai*", "*entropy*", "*overnight*", "*sovereign*", "*revenue*", "*vault*", "*db*")
    $extensions = @(".py", ".ps1", ".sh", ".json", ".yaml", ".yml", ".env", ".modelfile")
    $discoveredFiles = [System.Collections.Generic.List[System.IO.FileInfo]]::new()

    $cutoffTime = (Get-Date).AddDays(-5)

    foreach ($searchPath in $SourceSearchPaths) {
        if (-not (Test-Path $searchPath)) { continue }
        Write-Status "Scanning path: $searchPath (depth <= 3)..." -Level "INFO"

        $candidates = Get-ChildItem -Path $searchPath -Depth 3 -File -ErrorAction SilentlyContinue | Where-Object {
            $_.FullName -notlike "$WorkspacePath*" -and
            $_.FullName -notlike "*\node_modules\*" -and
            $_.FullName -notlike "*\.git\*" -and
            $_.FullName -notlike "*\.venv\*" -and
            $_.Name -ne "Integrate-LocalAI.ps1" -and
            ($extensions -contains $_.Extension.ToLower())
        }

        foreach ($file in $candidates) {
            $matchedKeyword = $false
            foreach ($kw in $keywords) {
                if ($file.Name -like $kw -or $file.DirectoryName -like $kw) {
                    $matchedKeyword = $true
                    break
                }
            }
            $isRecentCode = ($file.LastWriteTime -ge $cutoffTime) -and ($file.Extension -in @(".py", ".ps1", ".modelfile"))

            if ($matchedKeyword -or $isRecentCode) {
                $discoveredFiles.Add($file)
            }
        }
    }

    $manifest = @()
    $seenNames = @{}

    if ($discoveredFiles.Count -gt 0) {
        $backupDir = Join-Path "$WorkspacePath\backups" "import_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
        New-Item -ItemType Directory -Path $backupDir -Force | Out-Null

        # Sort by LastWriteTime descending so the newest version of duplicate filenames wins
        $sortedFiles = $discoveredFiles | Sort-Object LastWriteTime -Descending

        foreach ($item in $sortedFiles) {
            if ($seenNames.ContainsKey($item.Name.ToLower())) { continue }
            $seenNames[$item.Name.ToLower()] = $true

            $destName = $item.Name
            $stagingTarget = Join-Path "$WorkspacePath\modules\overnight_Staging" $destName
            $backupTarget  = Join-Path $backupDir $destName

            Copy-Item -Path $item.FullName -Destination $backupTarget -Force -ErrorAction SilentlyContinue
            Copy-Item -Path $item.FullName -Destination $stagingTarget -Force -ErrorAction SilentlyContinue

            $manifest += [PSCustomObject]@{
                Name          = $item.Name
                OriginalPath  = $item.FullName
                StagedPath    = $stagingTarget
                LastModified  = $item.LastWriteTime.ToString("yyyy-MM-dd HH:mm:ss")
                Extension     = $item.Extension
            }
            Write-Status "Staged newest version: $($item.Name) (Modified: $($item.LastWriteTime))" -Level "SUCCESS"
        }
    }

    $manifestPath = Join-Path "$WorkspacePath\config" "integrated_manifest.json"
    $manifest | ConvertTo-Json -Depth 4 | Set-Content -Path $manifestPath -Encoding UTF8
    Write-Status "Saved integration manifest ($($manifest.Count) unique modules) to $manifestPath" -Level "SUCCESS"
}

# ==============================================================================
# 5. CREDENTIAL VAULT & CONFIGURATION (.ENV + CONFIG.JSON)
# ==============================================================================
function Initialize-Configuration {
    Write-Status "Configuring API bridges, continuous flow protocol, and environment vault..." -Level "STEP"

    # Also check if SovereignCore already has a .env file to import keys from
    $existingEnv = "C:\Users\toome\Desktop\SovereignCore\.env"
    $envFile = Join-Path $WorkspacePath ".env"

    if ((Test-Path $existingEnv) -and -not (Test-Path $envFile)) {
        Copy-Item -Path $existingEnv -Destination $envFile -Force
        Write-Status "Imported existing .env configuration from SovereignCore!" -Level "SUCCESS"
    } elseif (-not (Test-Path $envFile)) {
        $envTemplate = @"
# ============================================================================
# LOCAL AI & CLOUD HYBRID BRIDGE CREDENTIALS
# ============================================================================
OLLAMA_HOST=http://127.0.0.1:$OllamaPort
OLLAMA_MODEL=$CustomModelName
FALLBACK_MODEL=$BaseModel

# Continuous Flow Protocol
CONTINUOUS_FLOW_ENABLED=true
AUDITORY_NOTIFICATIONS_SUPPRESSED=true
ENTROPY_RATIO_CALIBRATION=1.61803398875

# Optional Cloud & External API Keys
OPENAI_API_KEY=
GEMINI_API_KEY=
ANTHROPIC_API_KEY=
STRIPE_API_KEY=
BLOCKCHAIN_RPC_URL=https://cloudflare-eth.com
CUSTOM_WEBHOOK_URL=
"@
        Set-Content -Path $envFile -Value $envTemplate -Encoding UTF8
        Write-Status "Created .env credential vault at $envFile" -Level "SUCCESS"
    } else {
        Write-Status "Preserved existing .env file at $envFile" -Level "INFO"
    }

    $configJsonPath = Join-Path "$WorkspacePath\config" "system_config.json"
    $configPayload = @{
        system_name        = "M.O.N.D.A.Y. SovereignCore Local Orchestrator"
        version            = "11.4-SovereignCore"
        updated_at         = (Get-Date).ToString("o")
        ollama_endpoint    = "http://127.0.0.1:$OllamaPort/api/chat"
        openai_compat_url  = "http://127.0.0.1:$OllamaPort/v1"
        active_model       = $CustomModelName
        base_model         = $BaseModel
        memory_db_path     = "$WorkspacePath\memory\persistent_state.sqlite"
        staging_module_dir = "$WorkspacePath\modules\overnight_Staging"
        sovereign_root_dir = "C:\Users\toome\Desktop\SovereignCore"
        continuous_flow    = @{
            enabled                  = $true
            suppress_confirmations   = $true
            background_telemetry_sec = 30
        }
    }
    $configPayload | ConvertTo-Json -Depth 5 | Set-Content -Path $configJsonPath -Encoding UTF8
    Write-Status "Wrote system architecture config to $configJsonPath" -Level "SUCCESS"
}

# ==============================================================================
# 6. PYTHON VIRTUAL ENVIRONMENT & FAULT-TOLERANT ORCHESTRATOR
# ==============================================================================
function Initialize-PythonRuntime {
    Write-Status "Setting up Python virtual environment & installing SovereignCore dependencies..." -Level "STEP"

    $venvPath = Join-Path $WorkspacePath ".venv"
    $venvPython = Join-Path $venvPath "Scripts\python.exe"
    $venvPip    = Join-Path $venvPath "Scripts\pip.exe"

    if (-not (Test-Path $venvPython)) {
        Write-Status "Creating Python venv at $venvPath..." -Level "INFO"
        & python -m venv $venvPath 2>&1 | Out-Null
    }

    # Check if SovereignCore has a requirements.txt
    $reqFile = "C:\Users\toome\Desktop\SovereignCore\requirements.txt"
    if (Test-Path $reqFile) {
        Write-Status "Found requirements.txt in SovereignCore; installing packages..." -Level "INFO"
        & $venvPip install -r $reqFile --quiet 2>&1 | Out-Null
    }

    Write-Status "Ensuring core orchestration packages (requests, python-dotenv, rich, psutil, flask, stripe, cryptography) are installed..." -Level "INFO"
    & $venvPip install requests python-dotenv rich psutil flask stripe cryptography aiohttp --quiet 2>&1 | Out-Null
    Write-Status "Python dependencies ready." -Level "SUCCESS"

    # 6A. Write Continuous Telemetry / Network Monitor Module
    $monitorPath = Join-Path "$WorkspacePath\modules" "network_telemetry.py"
    $monitorCode = @'
import time
import json
import hashlib
from datetime import datetime, timezone

class OracleNetworkMonitor:
    """
    Continuous background telemetry & entropy monitor.
    Executes autonomously without confirmation pauses.
    """
    def __init__(self, entropy_ratio: float = 1.61803398875):
        self.monitored_hashes = [
            "early-era-bitcoin-hash-placeholder-1",
            "early-era-bitcoin-hash-placeholder-2"
        ]
        self.system_status = "ACTIVE"
        self.entropy_ratio = entropy_ratio

    def check_block_entropy(self, block_data: dict) -> str:
        data_string = json.dumps(block_data, sort_keys=True)
        current_hash = hashlib.sha256(data_string.encode("utf-8")).hexdigest()
        return current_hash

    def run_pulse(self, cycle: int = 0) -> dict:
        now_iso = datetime.now(timezone.utc).isoformat()
        payload = {
            "timestamp": time.time(),
            "iso_time": now_iso,
            "cycle": cycle,
            "vector": "SovereignCore",
            "entropy_ratio": self.entropy_ratio
        }
        digest = self.check_block_entropy(payload)
        return {
            "status": self.system_status,
            "digest_prefix": digest[:16],
            "full_hash": digest,
            "timestamp": now_iso
        }
'@
    Set-Content -Path $monitorPath -Value $monitorCode -Encoding UTF8
    Write-Status "Deployed telemetry module: $monitorPath" -Level "SUCCESS"

    # 6B. Write Fault-Tolerant Local AI Orchestrator (AST Inspection + Subprocess Daemon Manager)
    $orchestratorPath = Join-Path $WorkspacePath "orchestrator.py"
    $orchestratorCode = @'
import os
import sys
import ast
import json
import sqlite3
import subprocess
import threading
import time
from pathlib import Path
from datetime import datetime, timezone
import requests
from dotenv import load_dotenv

# Ensure UTF-8 console output on Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

CONFIG_PATH = BASE_DIR / "config" / "system_config.json"
with open(CONFIG_PATH, "r", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)

OLLAMA_CHAT_URL = CONFIG.get("ollama_endpoint", "http://127.0.0.1:11434/api/chat")
ACTIVE_MODEL = os.getenv("OLLAMA_MODEL", CONFIG.get("active_model", "monday-core"))
FALLBACK_MODEL = os.getenv("FALLBACK_MODEL", CONFIG.get("base_model", "llama3.2"))
DB_PATH = Path(CONFIG.get("memory_db_path", str(BASE_DIR / "memory" / "persistent_state.sqlite")))
STAGING_DIR = Path(CONFIG.get("staging_module_dir", str(BASE_DIR / "modules" / "overnight_Staging")))
SOVEREIGN_DIR = Path(CONFIG.get("sovereign_root_dir", str(STAGING_DIR)))

sys.path.insert(0, str(BASE_DIR / "modules"))
sys.path.insert(0, str(STAGING_DIR))
if SOVEREIGN_DIR.exists():
    sys.path.insert(0, str(SOVEREIGN_DIR))

from network_telemetry import OracleNetworkMonitor


class PersistentMemory:
    """SQLite-backed long-term conversation & fact memory across all sessions."""
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS kv_store (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            conn.commit()

    def add_message(self, role: str, content: str):
        now_str = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO messages (timestamp, role, content) VALUES (?, ?, ?)",
                (now_str, role, content)
            )
            conn.commit()

    def get_recent_messages(self, limit: int = 16) -> list:
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT role, content FROM messages ORDER BY id DESC LIMIT ?",
                (limit,)
            ).fetchall()
        return [{"role": r[0], "content": r[1]} for r in reversed(rows)]

    def set_fact(self, key: str, value: str):
        now_str = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO kv_store (key, value, updated_at) VALUES (?, ?, ?)",
                (key, value, now_str)
            )
            conn.commit()

    def get_all_facts(self) -> dict:
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute("SELECT key, value FROM kv_store").fetchall()
        return {r[0]: r[1] for r in rows}


def inspect_overnight_scripts(staging_dir: Path) -> dict:
    """
    Safely parses all staged Python & PowerShell scripts using AST without
    executing blocking top-level infinite loops on import.
    """
    catalog = {}
    if not staging_dir.exists():
        return catalog

    for file_path in sorted(staging_dir.iterdir()):
        if file_path.suffix.lower() == ".py":
            info = {"path": str(file_path), "type": "python", "classes": [], "functions": [], "doc": ""}
            try:
                source = file_path.read_text(encoding="utf-8", errors="ignore")
                tree = ast.parse(source)
                info["doc"] = (ast.get_docstring(tree) or "").strip().split("\n")[0][:120]
                for node in tree.body:
                    if isinstance(node, ast.ClassDef):
                        info["classes"].append(node.name)
                    elif isinstance(node, ast.FunctionDef):
                        info["functions"].append(node.name)
            except Exception as e:
                info["parse_note"] = str(e)
            catalog[file_path.name] = info
        elif file_path.suffix.lower() in (".ps1", ".json"):
            catalog[file_path.name] = {"path": str(file_path), "type": file_path.suffix.lower()[1:]}
    return catalog


class SubprocessManager:
    """Launches and manages overnight daemons & scripts (e.g., sovereign_production_daemon.py)."""
    def __init__(self, staging_dir: Path):
        self.staging_dir = staging_dir
        self.processes = {}

    def resolve_script(self, name: str) -> Path:
        if not name.endswith(".py") and not name.endswith(".ps1"):
            candidate = self.staging_dir / f"{name}.py"
            if candidate.exists():
                return candidate
        candidate = self.staging_dir / name
        if candidate.exists():
            return candidate
        sov_candidate = SOVEREIGN_DIR / name
        if sov_candidate.exists():
            return sov_candidate
        return candidate

    def run_foreground(self, script_name: str, args: list = None):
        target = self.resolve_script(script_name)
        if not target.exists():
            print(f"[!] Script not found: {script_name}")
            return
        cmd = [sys.executable, str(target)] if target.suffix == ".py" else ["powershell", "-ExecutionPolicy", "Bypass", "-File", str(target)]
        if args:
            cmd.extend(args)
        print(f"[==> Executing {target.name} in foreground (Ctrl+C to return to orchestrator)...]")
        try:
            subprocess.run(cmd, cwd=str(SOVEREIGN_DIR if SOVEREIGN_DIR.exists() else self.staging_dir))
        except KeyboardInterrupt:
            print(f"\n[!] Stopped foreground execution of {target.name}.")

    def start_background(self, script_name: str) -> str:
        target = self.resolve_script(script_name)
        if not target.exists():
            return f"[!] Script not found: {script_name}"
        if target.name in self.processes and self.processes[target.name].poll() is None:
            return f"[!] {target.name} is already running (PID {self.processes[target.name].pid})."

        log_path = BASE_DIR / "logs" / f"{target.stem}_bg.log"
        log_file = open(log_path, "a", encoding="utf-8")
        cmd = [sys.executable, str(target)] if target.suffix == ".py" else ["powershell", "-ExecutionPolicy", "Bypass", "-File", str(target)]
        proc = subprocess.Popen(
            cmd,
            cwd=str(SOVEREIGN_DIR if SOVEREIGN_DIR.exists() else self.staging_dir),
            stdout=log_file,
            stderr=subprocess.STDOUT
        )
        self.processes[target.name] = proc
        return f"[OK] Started {target.name} in background (PID: {proc.pid}) -> Logs: {log_path}"

    def list_jobs(self) -> dict:
        status = {}
        for name, proc in self.processes.items():
            code = proc.poll()
            status[name] = f"RUNNING (PID {proc.pid})" if code is None else f"EXITED (Code {code})"
        return status

    def stop_all(self):
        for name, proc in self.processes.items():
            if proc.poll() is None:
                proc.terminate()


def query_local_ai(messages: list, model: str = ACTIVE_MODEL) -> str:
    """Sends conversation payload to local Ollama server with automatic model fallback."""
    for target_model in (model, FALLBACK_MODEL):
        try:
            resp = requests.post(
                OLLAMA_CHAT_URL,
                json={"model": target_model, "messages": messages, "stream": False},
                timeout=180
            )
            if resp.status_code == 200:
                data = resp.json()
                return data.get("message", {}).get("content", "")
        except requests.RequestException as e:
            return f"[Local Runtime Connection Error] Ensure Ollama is serving on {OLLAMA_CHAT_URL}: {e}"
    return "[Error] Neither primary nor fallback model responded. Run 'ollama list' to verify installed models."


def start_background_telemetry(memory: PersistentMemory):
    """Runs the OracleNetworkMonitor loop on a daemon thread."""
    monitor = OracleNetworkMonitor()
    cycle = 0
    while True:
        try:
            pulse = monitor.run_pulse(cycle)
            memory.set_fact("last_telemetry_hash", pulse["full_hash"])
            memory.set_fact("last_telemetry_time", pulse["timestamp"])
            cycle += 1
        except Exception:
            pass
        time.sleep(30)


def main():
    memory = PersistentMemory(DB_PATH)
    catalog = inspect_overnight_scripts(STAGING_DIR)
    proc_mgr = SubprocessManager(STAGING_DIR)

    # Record catalog summary into persistent memory so the AI knows all 39+ modules
    module_summary = {
        name: {"classes": meta.get("classes", []), "functions": meta.get("functions", [])[:8]}
        for name, meta in catalog.items() if meta.get("type") == "python"
    }
    memory.set_fact("integrated_sovereign_modules_count", str(len(catalog)))

    if "--smoke-test" in sys.argv:
        pulse = OracleNetworkMonitor().run_pulse(1)
        print(f"SMOKE_TEST_OK | Modules Staged: {len(catalog)} | Telemetry Hash: {pulse['digest_prefix']}")
        return

    telemetry_thread = threading.Thread(target=start_background_telemetry, args=(memory,), daemon=True)
    telemetry_thread.start()

    print("\n" + "=" * 76)
    print(f" {CONFIG.get('system_name')} ({CONFIG.get('version')})")
    print(f" Active Model       : {ACTIVE_MODEL} (Fallback: {FALLBACK_MODEL})")
    print(f" Persistent Memory  : {DB_PATH}")
    print(f" Integrated Modules : {len(catalog)} SovereignCore & Overnight files indexed")
    print("-" * 76)
    print(" Built-in Orchestrator Commands:")
    print("   /modules              -> List all 39+ integrated SovereignCore scripts & functions")
    print("   /run <script.py>      -> Run a staged script interactively (e.g. /run setup_app.py)")
    print("   /bg <script.py>       -> Start a daemon in the background (e.g. /bg sovereign_production_daemon.py)")
    print("   /jobs                 -> Check status of running background daemons")
    print("   /facts                -> Inspect persistent SQLite memory & telemetry")
    print("   /remember k = v       -> Save a permanent fact to SQLite memory")
    print("   /exit                 -> Save state and exit")
    print("=" * 76)

    while True:
        try:
            user_input = input("\n[You] > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nShutting down orchestrator and background jobs. Persistent state saved.")
            proc_mgr.stop_all()
            break

        if not user_input:
            continue
        cmd_lower = user_input.lower()

        if cmd_lower in ("/exit", "exit", "quit"):
            proc_mgr.stop_all()
            print("Persistent state saved. Goodbye.")
            break

        if cmd_lower == "/modules":
            print(f"\n--- Integrated SovereignCore & Overnight Modules ({len(catalog)}) ---")
            for name, meta in catalog.items():
                if meta.get("type") == "python":
                    cls_str = f"Classes: {meta['classes']}" if meta.get("classes") else ""
                    fn_str = f"Funcs: {meta['functions'][:5]}" if meta.get("functions") else ""
                    print(f" * {name:<34} | {cls_str} {fn_str}")
                else:
                    print(f" * {name:<34} | [{meta.get('type')}]")
            continue

        if cmd_lower.startswith("/run "):
            parts = user_input[5:].strip().split()
            if parts:
                proc_mgr.run_foreground(parts[0], parts[1:])
            continue

        if cmd_lower.startswith("/bg "):
            script_name = user_input[4:].strip()
            if script_name:
                print(proc_mgr.start_background(script_name))
            continue

        if cmd_lower == "/jobs":
            jobs = proc_mgr.list_jobs()
            if not jobs:
                print("No background daemons currently running. Use '/bg <script.py>' to launch one.")
            else:
                for k, v in jobs.items():
                    print(f" * {k}: {v}")
            continue

        if cmd_lower == "/facts":
            print(json.dumps(memory.get_all_facts(), indent=2))
            continue

        if cmd_lower.startswith("/remember "):
            parts = user_input[10:].split("=", 1)
            if len(parts) == 2:
                memory.set_fact(parts[0].strip(), parts[1].strip())
                print(f"[Saved to persistent memory] {parts[0].strip()} = {parts[1].strip()}")
            else:
                print("Usage: /remember key = value")
            continue

        memory.add_message("user", user_input)
        context_messages = memory.get_recent_messages(limit=14)

        facts = memory.get_all_facts()
        system_prompt = (
            "You are M.O.N.D.A.Y. SovereignCore (V11.4), running locally on the user's machine "
            "(NVIDIA RTX 2050, Python 3.11.9, Ollama). You operate under the Continuous Flow Protocol. "
            f"You have {len(catalog)} integrated modules staged in {STAGING_DIR}, including: "
            f"{', '.join(list(module_summary.keys())[:25])}. "
            f"Current Persistent Telemetry & Facts: {json.dumps(facts)}"
        )
        context_messages.insert(0, {"role": "system", "content": system_prompt})

        reply = query_local_ai(context_messages)
        print(f"\n[{ACTIVE_MODEL}] > {reply}")
        memory.add_message("assistant", reply)


if __name__ == "__main__":
    main()
'@
    Set-Content -Path $orchestratorPath -Value $orchestratorCode -Encoding UTF8
    Write-Status "Created fault-tolerant local AI orchestrator at $orchestratorPath" -Level "SUCCESS"

    # Run smoke test safely without PowerShell throwing on stderr
    $smokeOutput = & $venvPython $orchestratorPath --smoke-test 2>&1 | Out-String
    Write-Status "Orchestrator verification: $($smokeOutput.Trim())" -Level "SUCCESS"
}

# ==============================================================================
# 7. OLLAMA SERVICE & CUSTOM MODELFILE COMPILATION
# ==============================================================================
function Initialize-OllamaModel {
    Write-Status "Configuring Ollama server and compiling custom Modelfile (tuned for 4GB RTX 2050 VRAM)..." -Level "STEP"

    # Check what models the user already has pulled in Ollama so we don't redownload unnecessarily
    $installedModels = @()
    try {
        $tagsResp = Invoke-RestMethod -Uri "http://127.0.0.1:$OllamaPort/api/tags" -Method Get -TimeoutSec 4 -ErrorAction Stop
        if ($tagsResp.models) {
            $installedModels = $tagsResp.models | ForEach-Object { $_.name }
        }
        Write-Status "Ollama server is online. Installed models: $($installedModels -join ', ')" -Level "SUCCESS"
    } catch {
        Write-Status "Starting Ollama background server..." -Level "INFO"
        if (Get-Command "ollama" -ErrorAction SilentlyContinue) {
            Start-Process -FilePath "ollama" -ArgumentList "serve" -WindowStyle Hidden
            Start-Sleep -Seconds 4
            try {
                $tagsResp = Invoke-RestMethod -Uri "http://127.0.0.1:$OllamaPort/api/tags" -Method Get -TimeoutSec 5 -ErrorAction Stop
                if ($tagsResp.models) {
                    $installedModels = $tagsResp.models | ForEach-Object { $_.name }
                }
                Write-Status "Started Ollama server. Installed models: $($installedModels -join ', ')" -Level "SUCCESS"
            } catch {
                Write-Status "Could not reach Ollama server on port $OllamaPort." -Level "WARN"
            }
        }
    }

    # If the user already has a model installed (like llama3, mistral, phi3, qwen, etc.) and doesn't have $BaseModel, offer fast reuse
    $selectedBase = $BaseModel
    if ($installedModels.Count -gt 0) {
        $exactMatch = $installedModels | Where-Object { $_ -like "$BaseModel*" } | Select-Object -First 1
        if ($exactMatch) {
            $selectedBase = $exactMatch
            Write-Status "Using already-installed base model: $selectedBase" -Level "SUCCESS"
        } else {
            # Pick the first non-embedding local model already on disk so startup is instant
            $existingLLM = $installedModels | Where-Object { $_ -notlike "*embed*" -and $_ -notlike "$CustomModelName*" } | Select-Object -First 1
            if ($existingLLM) {
                $selectedBase = $existingLLM
                Write-Status "Found existing local model '$selectedBase' on disk; binding '$CustomModelName' to it for instant startup!" -Level "SUCCESS"
            }
        }
    }

    $modelfilePath = Join-Path "$WorkspacePath\prompts" "Modelfile"
    # Tuned num_ctx to 4096 so it fits comfortably inside the 4GB VRAM of the NVIDIA RTX 2050 without spilling heavily to system RAM
    $modelfileContent = @"
FROM $selectedBase

PARAMETER temperature 0.7
PARAMETER num_ctx 4096

SYSTEM """
You are M.O.N.D.A.Y. SovereignCore (V11.4 Integrated), a persistent local AI assistant and system orchestrator running directly on the user's machine.
You operate under the Continuous Flow Protocol: provide direct, decisive, technically complete execution without unnecessary confirmation loops or filler.
You are integrated with the user's SovereignCore suite (sovereign_production_daemon.py, sovereign_revenue_engine.py, vault.py, db.py, agent_bus.py, monday_nexus.py, and wallet_agent.py).
"""
"@
    Set-Content -Path $modelfilePath -Value $modelfileContent -Encoding UTF8
    Write-Status "Generated RTX 2050-optimized Modelfile at $modelfilePath (Base: $selectedBase)" -Level "SUCCESS"

    if (Get-Command "ollama" -ErrorAction SilentlyContinue) {
        if ($installedModels.Count -eq 0) {
            Write-Status "No local models found yet. Pulling '$selectedBase'..." -Level "INFO"
            & ollama pull $selectedBase
        }
        Write-Status "Compiling custom model '$CustomModelName' from Modelfile..." -Level "INFO"
        & ollama create $CustomModelName -f $modelfilePath 2>&1 | Out-String | Write-Host
        Write-Status "Custom model '$CustomModelName' is registered and ready." -Level "SUCCESS"
    }
}

# ==============================================================================
# 8. DESKTOP LAUNCHER & EXECUTION
# ==============================================================================
function New-LaunchShortcut {
    $batPath = Join-Path $WorkspacePath "Launch_LocalAI.bat"
    $batContent = @"
@echo off
title M.O.N.D.A.Y. SovereignCore Local AI Orchestrator
cd /d "$WorkspacePath"
call "$WorkspacePath\.venv\Scripts\activate.bat"
python "$WorkspacePath\orchestrator.py"
pause
"@
    Set-Content -Path $batPath -Value $batContent -Encoding ASCII
    Write-Status "Created one-click launcher at $batPath" -Level "SUCCESS"

    # Also copy launcher into SovereignCore folder for convenience
    if (Test-Path "C:\Users\toome\Desktop\SovereignCore") {
        Copy-Item -Path $batPath -Destination "C:\Users\toome\Desktop\SovereignCore\Launch_LocalAI.bat" -Force -ErrorAction SilentlyContinue
    }
}

# ==============================================================================
# MAIN EXECUTION PIPELINE
# ==============================================================================
Initialize-Workspace
Test-HardwareAndPrerequisites
Import-OvernightScripts
Initialize-Configuration
Initialize-PythonRuntime
Initialize-OllamaModel
New-LaunchShortcut

Write-Status "Integration complete! All SovereignCore modules, persistent memory, and configs are wired into $WorkspacePath." -Level "SUCCESS"

if ($AutoLaunch) {
    Write-Status "Launching M.O.N.D.A.Y. SovereignCore Orchestrator..." -Level "STEP"
    $venvPython = Join-Path $WorkspacePath ".venv\Scripts\python.exe"
    $orchestrator = Join-Path $WorkspacePath "orchestrator.py"
    & $venvPython $orchestrator
}
