# Teammate computer

Needs Docker (Docker Desktop on Mac and Windows).

1. Put this person's Cloudflare service token in `teammate/secrets/cf-id` and `teammate/secrets/cf-secret`, one value per file. Never commit or send them.
2. Start: `DEVICE_NAME=<name>-<computer> docker compose -f teammate/compose.yml up -d --build`
3. Sign in, once each:
   ```bash
   alias dc='DEVICE_NAME=x docker compose -f teammate/compose.yml exec -u agent -e HOME=/home/agent teammate'
   dc multica login --token      # asks for a token made in Multica
   dc claude                     # then /login
   dc codex login --device-auth
   ```
4. Check: `docker compose -f teammate/compose.yml logs -f`

Do not set `OPENAI_API_KEY` or `ANTHROPIC_API_KEY`: work would be billed to the API and Codex usage would not be read.
