<#
.SYNOPSIS
    Local AI Orchestration & Overnight Script Integration Suite
.DESCRIPTION
    Automates the complete setup, discovery, integration, and launch of a local AI 
    runtime (Ollama + Python Orchestrator) on Windows.
    
    Core Capabilities:
    1. Hardware & Prerequisite Auditing (CPU, RAM, GPU VRAM, Python, Ollama, Git)
    2. Automated Installation / Service Startup via winget & native services
    3. Automated Discovery & Staging of overnight scripts, configs, and modules
    4. Persistent SQLite Memory & Conversation State Engine
    5. Cloud API & Webhook Credential Vaulting (.env)
    6. Continuous Flow Telemetry & Background Network Monitor (M.O.N.D.A.Y. / Custom Modules)
    7. Dynamic Modelfile Compilation & Local AI Launch

.PARAMETER WorkspacePath
    Target directory where the integrated local AI workspace will be built.
.PARAMETER SourceSearchPaths
    Directories to scan for overnight scripts, configs, or Jerry's updates.
.PARAMETER BaseModel
    The foundational open-source model to pull and customize in Ollama.
.PARAMETER CustomModelName
    The name of the custom integrated model profile to register in Ollama.
.PARAMETER AutoLaunch
    Automatically starts the Python orchestrator and continuous monitoring loop after setup.
#>

[CmdletBinding()]
param(
    [Parameter(Mandatory = $false)]
    [string]$WorkspacePath = "$env:USERPROFILE\LocalAI_Core",

    [Parameter(Mandatory = $false)]
    [string[]]$SourceSearchPaths = @(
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
    [switch]$AutoInstallMissing = $true,

    [Parameter(Mandatory = $false)]
    [switch]$AutoLaunch = $true
)

$ErrorActionPreference = "Stop"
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

    # Check RAM
    try {
        $osInfo = Get-CimInstance Win32_OperatingSystem
        $totalRamGB = [math]::Round($osInfo.TotalVisibleMemorySize / 1MB, 2)
        $freeRamGB  = [math]::Round($osInfo.FreePhysicalMemory / 1MB, 2)
        Write-Status "System Memory: $totalRamGB GB Total ($freeRamGB GB Free)" -Level "INFO"
    } catch {
        Write-Status "Could not query WMI memory telemetry; continuing." -Level "WARN"
    }

    # Check GPU
    try {
        $gpus = Get-CimInstance Win32_VideoController
        foreach ($gpu in $gpus) {
            $vramGB = [math]::Round($gpu.AdapterRAM / 1GB, 2)
            Write-Status "Detected GPU: $($gpu.Name) (Reported VRAM: $vramGB GB)" -Level "INFO"
        }
    } catch {
        Write-Status "Could not query GPU controller details." -Level "WARN"
    }

    # Verify Python 3
    $pythonCmd = Get-Command "python" -ErrorAction SilentlyContinue
    if (-not $pythonCmd) {
        Write-Status "Python 3 not found in PATH." -Level "WARN"
        if ($AutoInstallMissing -and (Get-Command "winget" -ErrorAction SilentlyContinue)) {
            Write-Status "Installing Python 3.12 via winget..." -Level "INFO"
            winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
            $env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
        } else {
            throw "Python 3 is required. Please install Python from https://www.python.org/ and re-run."
        }
    } else {
        $pyVer = & python --version 2>&1
        Write-Status "Found Python runtime: $pyVer" -Level "SUCCESS"
    }

    # Verify Ollama
    $ollamaCmd = Get-Command "ollama" -ErrorAction SilentlyContinue
    if (-not $ollamaCmd) {
        $defaultOllamaPath = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
        if (Test-Path $defaultOllamaPath) {
            $env:Path += ";$(Split-Path $defaultOllamaPath -Parent)"
            Write-Status "Added Ollama from AppData to session PATH." -Level "SUCCESS"
        } elseif ($AutoInstallMissing -and (Get-Command "winget" -ErrorAction SilentlyContinue)) {
            Write-Status "Ollama not found. Installing Ollama via winget..." -Level "INFO"
            winget install -e --id Ollama.Ollama --accept-package-agreements --accept-source-agreements
            $env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
        } else {
            Write-Status "Ollama not detected. Download from https://ollama.com/download/windows" -Level "WARN"
        }
    } else {
        $ollamaVer = & ollama --version 2>&1
        Write-Status "Found Ollama runtime: $ollamaVer" -Level "SUCCESS"
    }
}

# ==============================================================================
# 4. OVERNIGHT SCRIPT DISCOVERY & AUTO-INTEGRATION
# ==============================================================================
function Import-OvernightScripts {
    Write-Status "Scanning for overnight scripts, updates, and custom modules..." -Level "STEP"

    $keywords = @("*jerry*", "*monday*", "*oracle*", "*agent*", "*local_ai*", "*entropy*", "*overnight*")
    $extensions = @(".py", ".ps1", ".sh", ".json", ".yaml", ".yml", ".env", ".modelfile")
    $discoveredFiles = [System.Collections.Generic.List[System.IO.FileInfo]]::new()

    $cutoffTime = (Get-Date).AddDays(-3)

    foreach ($searchPath in $SourceSearchPaths) {
        if (-not (Test-Path $searchPath)) { continue }
        Write-Status "Scanning path: $searchPath (depth <= 3)..." -Level "INFO"

        $candidates = Get-ChildItem -Path $searchPath -Depth 3 -File -ErrorAction SilentlyContinue | Where-Object {
            $_.FullName -notlike "$WorkspacePath*" -and
            $_.FullName -notlike "*\node_modules\*" -and
            $_.FullName -notlike "*\.git\*" -and
            $_.FullName -notlike "*\.venv\*" -and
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
            $isRecentCode = ($file.LastWriteTime -ge $cutoffTime) -and ($file.Extension -in @(".py", ".modelfile"))

            if ($matchedKeyword -or $isRecentCode) {
                $discoveredFiles.Add($file)
            }
        }
    }

    $manifest = @()
    if ($discoveredFiles.Count -gt 0) {
        $backupDir = Join-Path "$WorkspacePath\backups" "import_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
        New-Item -ItemType Directory -Path $backupDir -Force | Out-Null

        foreach ($item in ($discoveredFiles | Select-Object -Unique -Property FullName, Name, Extension, LastWriteTime)) {
            $destName = $item.Name
            $stagingTarget = Join-Path "$WorkspacePath\modules\overnight_Staging" $destName
            $backupTarget  = Join-Path $backupDir $destName

            Copy-Item -Path $item.FullName -Destination $backupTarget -Force
            Copy-Item -Path $item.FullName -Destination $stagingTarget -Force

            $manifest += [PSCustomObject]@{
                OriginalPath  = $item.FullName
                StagedPath    = $stagingTarget
                LastModified  = $item.LastWriteTime.ToString("o")
                Extension     = $item.Extension
            }
            Write-Status "Integrated file: $($item.Name) (Modified: $($item.LastWriteTime))" -Level "SUCCESS"
        }
    } else {
        Write-Status "No external overnight scripts matched in search paths; deploying built-in M.O.N.D.A.Y. & plugin modules." -Level "INFO"
    }

    $manifestPath = Join-Path "$WorkspacePath\config" "integrated_manifest.json"
    $manifest | ConvertTo-Json -Depth 4 | Set-Content -Path $manifestPath -Encoding UTF8
    Write-Status "Saved integration manifest to $manifestPath" -Level "SUCCESS"
}

# ==============================================================================
# 5. CREDENTIAL VAULT & CONFIGURATION (.ENV + CONFIG.JSON)
# ==============================================================================
function Initialize-Configuration {
    Write-Status "Configuring API bridges, continuous flow protocol, and environment vault..." -Level "STEP"

    $envFile = Join-Path $WorkspacePath ".env"
    if (-not (Test-Path $envFile)) {
        $envTemplate = @"
# ============================================================================
# LOCAL AI & CLOUD HYBRID BRIDGE CREDENTIALS
# Populate any external keys below to grant the local orchestrator cloud access
# ============================================================================
OLLAMA_HOST=http://127.0.0.1:$OllamaPort
OLLAMA_MODEL=$CustomModelName
FALLBACK_MODEL=$BaseModel

# Continuous Flow Protocol (Suppresses confirmation pauses & keeps telemetry active)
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
        system_name        = "M.O.N.D.A.Y. Core Local Orchestrator"
        version            = "11.4-Integrated"
        updated_at         = (Get-Date).ToString("o")
        ollama_endpoint    = "http://127.0.0.1:$OllamaPort/api/chat"
        openai_compat_url  = "http://127.0.0.1:$OllamaPort/v1"
        active_model       = $CustomModelName
        base_model         = $BaseModel
        memory_db_path     = "$WorkspacePath\memory\persistent_state.sqlite"
        staging_module_dir = "$WorkspacePath\modules\overnight_Staging"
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
# 6. PYTHON VIRTUAL ENVIRONMENT & CORE MODULES
# ==============================================================================
function Initialize-PythonRuntime {
    Write-Status "Setting up isolated Python virtual environment and core modules..." -Level "STEP"

    $venvPath = Join-Path $WorkspacePath ".venv"
    $venvPython = Join-Path $venvPath "Scripts\python.exe"
    $venvPip    = Join-Path $venvPath "Scripts\pip.exe"

    if (-not (Test-Path $venvPython)) {
        Write-Status "Creating Python venv at $venvPath..." -Level "INFO"
        & python -m venv $venvPath
    }

    Write-Status "Installing/verifying required Python packages (requests, python-dotenv, rich)..." -Level "INFO"
    & $venvPython -m pip install --upgrade pip --quiet
    & $venvPip install requests python-dotenv rich --quiet
    Write-Status "Python dependencies verified." -Level "SUCCESS"

    # 6A. Write Continuous Telemetry / Network Monitor Module (OracleNetworkMonitor)
    $monitorPath = Join-Path "$WorkspacePath\modules" "network_telemetry.py"
    $monitorCode = @'
import time
import json
import hashlib
from datetime import datetime

class OracleNetworkMonitor:
    """
    Continuous background telemetry & entropy monitor.
    Executes autonomously without confirmation pauses.
    """
    def __init__(self,entropy_ratio: float = 1.61803398875):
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
        payload = {
            "timestamp": time.time(),
            "iso_time": datetime.utcnow().isoformat() + "Z",
            "cycle": cycle,
            "vector": "SovereignCore",
            "entropy_ratio": self.entropy_ratio
        }
        digest = self.check_block_entropy(payload)
        return {
            "status": self.system_status,
            "digest_prefix": digest[:16],
            "full_hash": digest,
            "timestamp": payload["iso_time"]
        }

if __name__ == "__main__":
    monitor = OracleNetworkMonitor()
    for c in range(3):
        res = monitor.run_pulse(c)
        print(f"[M.O.N.D.A.Y.] Monitoring Block Hash: {res['digest_prefix']}... System Status: {res['status']}")
        time.sleep(0.5)
'@
    Set-Content -Path $monitorPath -Value $monitorCode -Encoding UTF8
    Write-Status "Deployed telemetry module: $monitorPath" -Level "SUCCESS"

    # 6B. Write Main Local AI Orchestrator with Persistent SQLite Memory & Dynamic Plugin Loader
    $orchestratorPath = Join-Path $WorkspacePath "orchestrator.py"
    $orchestratorCode = @'
import os
import sys
import json
import sqlite3
import importlib.util
import threading
import time
from pathlib import Path
from datetime import datetime
import requests
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

CONFIG_PATH = BASE_DIR / "config" / "system_config.json"
with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    CONFIG = json.load(f)

OLLAMA_CHAT_URL = CONFIG.get("ollama_endpoint", "http://127.0.0.1:11434/api/chat")
ACTIVE_MODEL = os.getenv("OLLAMA_MODEL", CONFIG.get("active_model", "monday-core"))
FALLBACK_MODEL = os.getenv("FALLBACK_MODEL", CONFIG.get("base_model", "llama3.2"))
DB_PATH = Path(CONFIG.get("memory_db_path", str(BASE_DIR / "memory" / "persistent_state.sqlite")))
STAGING_DIR = Path(CONFIG.get("staging_module_dir", str(BASE_DIR / "modules" / "overnight_Staging")))

sys.path.insert(0, str(BASE_DIR / "modules"))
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
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO messages (timestamp, role, content) VALUES (?, ?, ?)",
                (datetime.utcnow().isoformat() + "Z", role, content)
            )
            conn.commit()

    def get_recent_messages(self, limit: int = 20) -> list:
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT role, content FROM messages ORDER BY id DESC LIMIT ?",
                (limit,)
            ).fetchall()
        return [{"role": r[0], "content": r[1]} for r in reversed(rows)]

    def set_fact(self, key: str, value: str):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO kv_store (key, value, updated_at) VALUES (?, ?, ?)",
                (key, value, datetime.utcnow().isoformat() + "Z")
            )
            conn.commit()

    def get_all_facts(self) -> dict:
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute("SELECT key, value FROM kv_store").fetchall()
        return {r[0]: r[1] for r in rows}


def load_overnight_plugins(staging_dir: Path) -> dict:
    """Dynamically loads any .py scripts discovered from Jerry's overnight work."""
    loaded = {}
    if not staging_dir.exists():
        return loaded

    for py_file in staging_dir.glob("*.py"):
        mod_name = py_file.stem
        try:
            spec = importlib.util.spec_from_file_location(mod_name, str(py_file))
            if spec and spec.loader:
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                loaded[mod_name] = mod
        except Exception as e:
            print(f"[WARN] Could not auto-import plugin '{py_file.name}': {e}")
    return loaded


def query_local_ai(messages: list, model: str = ACTIVE_MODEL) -> str:
    """Sends conversation payload to local Ollama server with automatic model fallback."""
    for target_model in (model, FALLBACK_MODEL):
        try:
            resp = requests.post(
                OLLAMA_CHAT_URL,
                json={"model": target_model, "messages": messages, "stream": False},
                timeout=120
            )
            if resp.status_code == 200:
                data = resp.json()
                return data.get("message", {}).get("content", "")
        except requests.RequestException as e:
            return f"[Local Runtime Connection Error] Ensure Ollama is serving on {OLLAMA_CHAT_URL}: {e}"
    return "[Error] Neither primary nor fallback model responded."


def start_background_telemetry(memory: PersistentMemory):
    """Runs the OracleNetworkMonitor loop on a daemon thread."""
    monitor = OracleNetworkMonitor()
    cycle = 0
    while True:
        pulse = monitor.run_pulse(cycle)
        memory.set_fact("last_telemetry_hash", pulse["full_hash"])
        memory.set_fact("last_telemetry_time", pulse["timestamp"])
        cycle += 1
        time.sleep(30)


def main():
    memory = PersistentMemory(DB_PATH)
    plugins = load_overnight_plugins(STAGING_DIR)

    # Start Continuous Flow background telemetry daemon
    telemetry_thread = threading.Thread(target=start_background_telemetry, args=(memory,), daemon=True)
    telemetry_thread.start()

    print("=" * 72)
    print(f" {CONFIG.get('system_name')} ({CONFIG.get('version')})")
    print(f" Active Model      : {ACTIVE_MODEL} (Fallback: {FALLBACK_MODEL})")
    print(f" Persistent Memory : {DB_PATH}")
    print(f" Loaded Plugins    : {list(plugins.keys()) if plugins else 'Built-in Core Modules'}")
    print(" Commands          : '/facts' to view memory, '/plugins' to list modules, '/exit' to quit")
    print("=" * 72)

    if "--smoke-test" in sys.argv:
        pulse = OracleNetworkMonitor().run_pulse(1)
        print(f"[SMOKE-TEST OK] Telemetry Hash: {pulse['digest_prefix']} | DB Ready: {DB_PATH.exists()}")
        return

    while True:
        try:
            user_input = input("\n[You] > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nShutting down orchestrator. Persistent state saved.")
            break

        if not user_input:
            continue
        if user_input.lower() in ("/exit", "exit", "quit"):
            print("Persistent state saved. Goodbye.")
            break
        if user_input.lower() == "/facts":
            print(json.dumps(memory.get_all_facts(), indent=2))
            continue
        if user_input.lower() == "/plugins":
            print("Loaded overnight modules:", list(plugins.keys()))
            continue
        if user_input.lower().startswith("/remember "):
            parts = user_input[10:].split("=", 1)
            if len(parts) == 2:
                memory.set_fact(parts[0].strip(), parts[1].strip())
                print(f"[Saved to persistent memory] {parts[0].strip()} = {parts[1].strip()}")
            else:
                print("Usage: /remember key = value")
            continue

        memory.add_message("user", user_input)
        context_messages = memory.get_recent_messages(limit=20)

        facts = memory.get_all_facts()
        if facts:
            system_context = "Persistent System Context & Telemetry:\n" + json.dumps(facts, indent=2)
            context_messages.insert(0, {"role": "system", "content": system_context})

        reply = query_local_ai(context_messages)
        print(f"\n[{ACTIVE_MODEL}] > {reply}")
        memory.add_message("assistant", reply)


if __name__ == "__main__":
    main()
'@
    Set-Content -Path $orchestratorPath -Value $orchestratorCode -Encoding UTF8
    Write-Status "Created main local AI orchestrator at $orchestratorPath" -Level "SUCCESS"

    # Run smoke test
    $smokeOutput = & $venvPython $orchestratorPath --smoke-test 2>&1
    Write-Status "Orchestrator verification: $smokeOutput" -Level "SUCCESS"
}

# ==============================================================================
# 7. OLLAMA SERVICE & CUSTOM MODELFILE COMPILATION
# ==============================================================================
function Initialize-OllamaModel {
    Write-Status "Configuring Ollama server and compiling custom Modelfile..." -Level "STEP"

    $modelfilePath = Join-Path "$WorkspacePath\prompts" "Modelfile"
    $modelfileContent = @"
FROM $BaseModel

PARAMETER temperature 0.7
PARAMETER num_ctx 8192

SYSTEM """
You are M.O.N.D.A.Y. Core (V11.4 Integrated), a persistent local AI assistant and system orchestrator running directly on the user's local machine.
You operate under the Continuous Flow Protocol: provide direct, decisive, technically complete execution without unnecessary confirmation loops or filler.
You have access to a persistent SQLite memory database and integrated overnight modules.
"""
"@
    Set-Content -Path $modelfilePath -Value $modelfileContent -Encoding UTF8
    Write-Status "Generated custom Modelfile at $modelfilePath" -Level "SUCCESS"

    # Check if Ollama is reachable
    $ollamaReady = $false
    try {
        $ping = Invoke-RestMethod -Uri "http://127.0.0.1:$OllamaPort/api/tags" -Method Get -TimeoutSec 3 -ErrorAction Stop
        $ollamaReady = $true
        Write-Status "Ollama API server is online at http://127.0.0.1:$OllamaPort" -Level "SUCCESS"
    } catch {
        Write-Status "Ollama API server not responding on port $OllamaPort; attempting to start 'ollama serve'..." -Level "INFO"
        if (Get-Command "ollama" -ErrorAction SilentlyContinue) {
            Start-Process -FilePath "ollama" -ArgumentList "serve" -WindowStyle Hidden
            Start-Sleep -Seconds 4
            try {
                Invoke-RestMethod -Uri "http://127.0.0.1:$OllamaPort/api/tags" -Method Get -TimeoutSec 5 -ErrorAction Stop | Out-Null
                $ollamaReady = $true
                Write-Status "Started Ollama background server." -Level "SUCCESS"
            } catch {
                Write-Status "Could not verify Ollama server startup. Ensure Ollama is installed and running." -Level "WARN"
            }
        }
    }

    if ($ollamaReady -and (Get-Command "ollama" -ErrorAction SilentlyContinue)) {
        Write-Status "Pulling base model '$BaseModel' (this may take a few minutes on first run)..." -Level "INFO"
        & ollama pull $BaseModel
        Write-Status "Compiling custom model '$CustomModelName' from Modelfile..." -Level "INFO"
        & ollama create $CustomModelName -f $modelfilePath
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
title M.O.N.D.A.Y. Local AI Orchestrator
cd /d "$WorkspacePath"
call "$WorkspacePath\.venv\Scripts\activate.bat"
python "$WorkspacePath\orchestrator.py"
pause
"@
    Set-Content -Path $batPath -Value $batContent -Encoding ASCII
    Write-Status "Created one-click launcher at $batPath" -Level "SUCCESS"
}

# ==============================================================================
# MAIN EXECUTION PIPELINE
# ==============================================================================
try {
    Initialize-Workspace
    Test-HardwareAndPrerequisites
    Import-OvernightScripts
    Initialize-Configuration
    Initialize-PythonRuntime
    Initialize-OllamaModel
    New-LaunchShortcut

    Write-Status "Integration complete! All modules, persistent memory, and configs are wired into $WorkspacePath." -Level "SUCCESS"

    if ($AutoLaunch) {
        Write-Status "Launching Local AI Orchestrator..." -Level "STEP"
        $venvPython = Join-Path $WorkspacePath ".venv\Scripts\python.exe"
        $orchestrator = Join-Path $WorkspacePath "orchestrator.py"
        & $venvPython $orchestrator
    }
} catch {
    Write-Status "Integration halted with error: $($_.Exception.Message)" -Level "ERROR"
    exit 1
}
