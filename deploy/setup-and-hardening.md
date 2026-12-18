# Setup and hardening commands used on the server

Replace the placeholders. Real passwords and API keys are never stored in this repository.

## 1. Packages and application user

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y nginx python3-venv python3-pip git postgresql-client curl htop
sudo useradd -r -m -d /opt/agentapp -s /usr/sbin/nologin agentsvc
sudo chown -R agentsvc:agentsvc /opt/agentapp && sudo chmod 750 /opt/agentapp
sudo -u agentsvc python3 -m venv /opt/agentapp/venv
sudo -u agentsvc /opt/agentapp/venv/bin/pip install -r requirements.txt
```

## 2. Configuration file (environment variables)

```bash
curl -o ~/global-bundle.pem https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem
sudo cp ~/global-bundle.pem /opt/agentapp/global-bundle.pem
sudo cp env.example /opt/agentapp/.env   # then edit the values
sudo chown agentsvc:agentsvc /opt/agentapp/.env && sudo chmod 600 /opt/agentapp/.env
```

## 3. Service and Nginx

```bash
sudo cp deploy/agentapp.service /etc/systemd/system/agentapp.service
sudo cp deploy/nginx-agentapp.conf /etc/nginx/sites-available/agentapp
sudo ln -sf /etc/nginx/sites-available/agentapp /etc/nginx/sites-enabled/agentapp
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl daemon-reload
sudo systemctl enable --now agentapp && sudo systemctl reload nginx
curl -s http://127.0.0.1/health
```

## 4. Firewall (UFW)

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw --force enable
sudo ufw status verbose
```

## 5. SSH hardening (key-based login only)

```bash
sudo tee /etc/ssh/sshd_config.d/01-hardening.conf > /dev/null <<'EOT'
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
PubkeyAuthentication yes
MaxAuthTries 3
LoginGraceTime 30
X11Forwarding no
EOT
sudo sshd -t && sudo systemctl reload ssh
```

## 6. fail2ban and automatic updates

```bash
sudo apt install -y fail2ban unattended-upgrades
sudo tee /etc/fail2ban/jail.d/sshd-local.conf > /dev/null <<'EOT'
[sshd]
enabled = true
maxretry = 5
findtime = 10m
bantime = 1h
EOT
sudo systemctl enable --now fail2ban
```

## 7. Backup and recovery

```bash
C="sslmode=verify-full sslrootcert=$HOME/global-bundle.pem"
pg_dump "host=$RDSHOST port=5432 dbname=agentdb user=appadmin $C" -Fc -f ~/backups/agentdb_$(date +%F_%H%M).dump
# restore test into a separate database
psql "host=$RDSHOST dbname=postgres user=appadmin $C" -c "CREATE DATABASE restore_test;"
pg_restore --no-owner --no-acl -d "host=$RDSHOST dbname=restore_test user=appadmin $C" ~/backups/<file>.dump
psql "host=$RDSHOST dbname=restore_test user=appadmin $C" -c "SELECT count(*) FROM tasks;"
psql "host=$RDSHOST dbname=postgres user=appadmin $C" -c "DROP DATABASE restore_test;"
```

An RDS manual snapshot (`agentic-db-manual-backup`) and automated backups (1 day retention) are also used.
