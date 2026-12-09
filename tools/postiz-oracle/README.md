# Self-hosted Postiz on the Oracle Always Free VM

Host: `ssh oracle` (see ~/.ssh/config). VM: x86 E2.1.Micro, 2 vCPU, 954 MB RAM, Ubuntu 24.04.
Stack lives in `~/postiz` on the VM. These files are the source; copy them up with scp after changes.

## What was done (8 Dec 2026)
- 4 GB swapfile (/swapfile, in /etc/fstab), swappiness 60.
- Docker 29 + Compose plugin (get.docker.com).
- iptables: ports 80 and 443 accepted, saved with netfilter-persistent.
- Lean compose (this folder): Caddy (HTTPS) + Postiz + one Postgres 17 (shared by Postiz and Temporal) + Redis + Temporal 1.28 with SQL visibility. No Elasticsearch, Temporal UI, admin tools or Spotlight: the official stack does not fit in 1 GB.
- Domain: `130-210-71-68.sslip.io` (free wildcard DNS for the VM's IP). Caddy gets the Let's Encrypt cert.
- Secrets: `~/postiz/.env` on the VM only (DOMAIN, JWT_SECRET, PG_PASSWORD, DISABLE_REGISTRATION, later FACEBOOK_APP_ID/SECRET, YOUTUBE_CLIENT_ID/SECRET). Never commit or print it.

## Result on the Micro VM (8 Dec 2026): does not fit
The stack installed and all containers started, but the Postiz backend never finished booting in 25+ minutes:
954 MB RAM with three Node processes (backend, frontend, orchestrator) plus Temporal pushed 1.7 GB into swap,
load average 10, ~46% iowait. Stack stopped (`docker compose stop`) so the VM stays usable. Images and volumes are kept.

Fix: run it on an Oracle Always Free **Ampere A1** instance (ARM, up to 4 OCPU / 24 GB free). Both the Postiz and
Temporal images publish arm64. Create the A1 instance (Ubuntu 24.04, 2 OCPU / 12 GB is plenty), add it to
~/.ssh/config, then re-run the same steps: Docker, these files, `.env`, `docker compose up -d`.
Ingress 80/443 must also be opened in that subnet's OCI security list.

## Operate
```
ssh oracle 'cd ~/postiz && sudo docker compose ps'
ssh oracle 'cd ~/postiz && sudo docker compose logs --tail 50 postiz'
ssh oracle 'cd ~/postiz && sudo docker compose pull && sudo docker compose up -d'   # update
```
After the first account exists, set `DISABLE_REGISTRATION=true` in `.env` and `docker compose up -d`.

## Still needed (owner)
1. OCI console: VCN > subnet > security list > add ingress TCP 80 and 443 from 0.0.0.0/0 (the VM firewall is open; Oracle's network firewall is not).
2. Open https://130-210-71-68.sslip.io and create the Postiz account (owner sets the password).
3. Instagram: Meta developer app (Business type) with Instagram Graph API; add the Postiz callback URL; @marktomarketig must be Business/Creator linked to a Facebook Page. Put FACEBOOK_APP_ID/SECRET in `.env`.
4. YouTube: Google Cloud OAuth client (web) with the Postiz callback URL; put YOUTUBE_CLIENT_ID/SECRET in `.env`. Uploads stay private until the YouTube API audit passes.
5. Connect both channels in the Postiz UI, then point the local CLI at this server (`postiz` CLI: set the server URL / API key from Postiz settings).
