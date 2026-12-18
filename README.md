# Agentic AI Assignment Assistant on AWS

**Course:** System and Network Administration, BSIT Part IV, University of Sindh, Jamshoro
**Student:** Duaa Nawab (2k23/IT/40)
**Assignment:** Cloud Infrastructure Setup for an Agentic AI System and Its Network

## What it does

A student types an instruction in a web page (English, Urdu or Roman Urdu).
An LLM decides which **tool (function)** to call. The app runs the tool against a
PostgreSQL database and shows the answer, the tools used and the saved history.

### Tools the agent can call

| Tool | What it does |
|------|--------------|
| `get_current_date` | Returns today's date (Pakistan time) to understand words like "tomorrow" or "Friday" |
| `add_task` | Saves a new task in the `tasks` table |
| `list_tasks` | Reads tasks (pending, done or all) |
| `mark_task_done` | Updates a task status to Done |

Every tool call is stored in the `agent_runs` table (agent execution history).

## Architecture

```
Browser --HTTP 80--> Nginx (reverse proxy)
                        |
                        v  127.0.0.1:8000
                  FastAPI + Uvicorn (systemd service "agentapp", user agentsvc)
                     |                         |
                     | HTTPS (OpenAI-compatible)| TLS verify-full, port 5432
                     v                         v
              Gemini LLM API         Amazon RDS PostgreSQL (private subnet)
```

## AWS infrastructure (region ap-southeast-2, Sydney)

* VPC `10.0.0.0/16` with 1 public subnet used (`10.0.0.0/20`) and 2 private subnets
  (`10.0.128.0/20`, `10.0.144.0/20`) in two Availability Zones, internet gateway, route tables
* EC2 `t3.micro`, Ubuntu Server 26.04 LTS, 20 GiB gp3, key pair `agentic-key`
* Security group `web-sg`: SSH 22 (admin IP and EC2 Instance Connect range), HTTP 80, HTTPS 443
* Security group `db-sg`: PostgreSQL 5432 only from `web-sg`
* RDS PostgreSQL `db.t4g.micro`, private (not publicly accessible), encrypted, automated backups

## Security measures

* Credentials only in `/opt/agentapp/.env` (mode 600, owned by the service user) - never in the code
* Dedicated Linux user `agentsvc`, application folder mode 750
* Database user `agent_app` with least privilege: SELECT, INSERT, UPDATE on `tasks`;
  SELECT, INSERT on `agent_runs` (no DELETE, no DROP, no CREATE)
* TLS with certificate verification (`verify-full`) between the app and the database
* UFW firewall: deny incoming, allow only 22 and 80
* SSH hardening: no password login, no root login, key-based authentication only
* fail2ban for SSH, unattended security updates
* Backup and recovery: `pg_dump` backup, restore test, RDS manual snapshot and automated backups

## Repository layout

```
app/            FastAPI application (main.py, agent.py, tools.py, db.py, static/index.html)
deploy/         systemd service, Nginx config, setup and hardening commands
schema.sql      Database users, tables and permissions
env.example    Configuration template (no real secrets)
requirements.txt  Python packages
```

## How to run on the server (short)

1. Create the database objects with `schema.sql` (as the admin user), set a password for `agent_app`.
2. Create `/opt/agentapp`, a Python venv and install `requirements.txt`.
3. Copy `app/` to `/opt/agentapp/app`, copy `env.example` to `/opt/agentapp/.env` and fill in the values.
4. Install `deploy/agentapp.service` and `deploy/nginx-agentapp.conf`, then start the service.

Full commands are in `deploy/setup-and-hardening.md`.

## API endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/` | Web page |
| POST | `/api/ask` | Send an instruction `{"message": "..."}` to the agent |
| GET | `/api/tasks` | List all tasks |
| GET | `/api/history` | Last 20 agent runs |
| GET | `/health` | Checks that the web app and the database work |

Demo address while the server is running: `http://13.210.217.158`
