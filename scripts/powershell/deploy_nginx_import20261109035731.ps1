# ==========================================
# ORACLE SYSTEMS // AUTOMATED NGINX & SSL DEPLOYMENT SCRIPT
# ==========================================
$ErrorActionPreference = "Stop"
$VpsUser = "root"
$VpsIp = "YOUR_ACTUAL_VPS_IP"
$Domain = "yourrealdomain.com"

Write-Host "[*] Initializing Nginx and SSL Deployment for $Domain..." -ForegroundColor Cyan

$NginxConfig = @"
server {
    listen 80;
    server_name $Domain www.$Domain;
    return 301 https://`$host`$request_uri;
}
server {
    listen 443 ssl;
    server_name $Domain www.$Domain;
    ssl_certificate /etc/letsencrypt/live/$Domain/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/$Domain/privkey.pem;
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host `$host;
        proxy_set_header X-Real-IP `$remote_addr;
        proxy_set_header X-Forwarded-For `$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto `$scheme;
    }
}
"@

$LocalConfigPath = "oraclesystems.conf"
[System.IO.File]::WriteAllText($LocalConfigPath, $NginxConfig, [System.Text.UTF8Encoding]::new($false))

Write-Host "[*] Connecting to remote server ($VpsIp) via SSH..." -ForegroundColor Yellow
ssh "${VpsUser}@${VpsIp}" "apt update && apt install nginx certbot python3-certbot-nginx -y"

Write-Host "[*] Uploading Nginx configuration..." -ForegroundColor Yellow
scp $LocalConfigPath "${VpsUser}@${VpsIp}:/etc/nginx/sites-available/oraclesystems"

Write-Host "[*] Configuring proxy rules, obtaining SSL certificate, and starting services..." -ForegroundColor Yellow
ssh "${VpsUser}@${VpsIp}" @"
ln -sf /etc/nginx/sites-available/oraclesystems /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t
certbot --nginx -d $Domain -d www.$Domain --non-interactive --agree-tos -m admin@$Domain --redirect
systemctl restart nginx
"@

Remove-Item $LocalConfigPath -ErrorAction SilentlyContinue
Write-Host "[+] Success! Nginx reverse proxy and SSL certificate are fully active for https://$Domain" -ForegroundColor Green