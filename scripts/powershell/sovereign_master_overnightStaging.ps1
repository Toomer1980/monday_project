Write-Host 'SovereignCore Full Stack Initialized.' -ForegroundColor Green
$Components = @{'HUD'='hud.py'; 'Wallet'='wallet_agent.py'; 'Valuation'='valuation.py'; 'Supervisor'='meta_supervisor.py'; 'Intel'='intel_analyst.py'}
foreach ($k in $Components.Keys) { Start-Process python -ArgumentList $Components[$k] }
