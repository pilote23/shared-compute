# Teammate computer

Needs git and Docker (Docker Desktop on Mac and Windows). Run everything from the repository folder.

1. Device name, shown in Multica: `echo "DEVICE_NAME=<name>-<computer>" > teammate/.env`
2. This person's own Cloudflare service token, one value per file. Never commit or send them. On a Mac:
   ```bash
   read -rs "v?Client ID: "; printf %s "$v" > teammate/secrets/cf-id; echo
   read -rs "v?Client Secret: "; printf %s "$v" > teammate/secrets/cf-secret; echo; unset v
   chmod 600 teammate/secrets/cf-*
   ```
3. Start: `docker compose -f teammate/compose.yml up -d --build`
4. Sign in, once each:
   ```bash
   dc() { docker compose -f teammate/compose.yml exec -u agent -e HOME=/home/agent teammate "$@"; }
   dc multica login --token      # paste the token made in Multica
   dc claude                     # sign in, then /exit
   dc codex login --device-auth
   ```
5. Restart so that the daemon sees both logins, then check:
   ```bash
   docker compose -f teammate/compose.yml restart
   docker compose -f teammate/compose.yml logs --tail 30
   ```

Do not set `OPENAI_API_KEY` or `ANTHROPIC_API_KEY`: work would be billed to the API and Codex usage would not be read.
