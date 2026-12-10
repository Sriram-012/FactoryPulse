# Deployment (low-cost VPS, Docker Compose, automatic HTTPS)

Target: one small Linux VPS (about 4-6 USD/month, 1-2 GB RAM, e.g. Hetzner CX22, DigitalOcean, Vultr or AWS Lightsail) running Docker. Stack is unchanged: PostgreSQL, Mosquitto, FastAPI, simulator, plus Caddy for HTTPS.

Security design:
- PostgreSQL and Mosquitto publish **no ports**; they are reachable only on the private Docker network.
- Only Caddy exposes ports 80/443. The API listens on 127.0.0.1 only.
- PostgreSQL data lives in the named volume `pgdata` and survives restarts and redeploys.

## Steps

1. **Create the VPS** (Ubuntu 24.04). Note its public IP. Firewall: allow 22, 80, 443 only.
2. **Get a domain** and add a DNS **A record**: `factorypulse.yourdomain.com` -> VPS IP. (Free subdomain services such as DuckDNS also work.)
3. **Install Docker** on the VPS:
   ```bash
   ssh root@VPS_IP
   curl -fsSL https://get.docker.com | sh
   ```
4. **Get the code:**
   ```bash
   git clone https://github.com/YOUR_USER/factorypulse.git && cd factorypulse
   ```
5. **Enter environment variables** on the server by creating the `.env` file (this is the only place secrets go):
   ```bash
   cp .env.example .env
   nano .env
   ```
   Set: `POSTGRES_PASSWORD`, `MQTT_PASSWORD`, `ADMIN_API_KEY` (generate with `python3 -c "import secrets;print(secrets.token_urlsafe(32))"`) and `DOMAIN` (your hostname). Keep `POSTGRES_HOST=db` and `MQTT_HOST=mqtt`. `chmod 600 .env`.
6. **Start everything:**
   ```bash
   docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
   ```
   Caddy obtains a Let's Encrypt certificate automatically once DNS resolves.
7. **Verify:** `curl https://YOUR_DOMAIN/health` should return `{"status":"ok","database":"up","mqtt":"up"}`; open `https://YOUR_DOMAIN` and `/docs`.
8. **Update later:** `git pull && docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build`.
9. **Backup:** `docker compose exec db pg_dump -U factorypulse factorypulse > backup.sql`

Note: changing `POSTGRES_PASSWORD` after the first start does not change the existing database password; recreate the volume or use `ALTER USER`.
