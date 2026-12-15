import subprocess
import os

class ToolSandbox:
    def __init__(self, workspace_dir):
        self.workspace_dir = workspace_dir

    def execute_script(self, script_name, timeout=10):
        script_path = os.path.join(self.workspace_dir, script_name)
        if not os.path.exists(script_path):
            return {"status": "error", "output": f"Script {script_name} not found."}
        try:
            result = subprocess.run(["python", script_path], capture_output=True, text=True, timeout=timeout, cwd=self.workspace_dir)
            if result.returncode == 0:
                return {"status": "success", "output": result.stdout}
            else:
                return {"status": "runtime_error", "output": result.stderr}
        except Exception as e:
            return {"status": "exception", "output": str(e)}
