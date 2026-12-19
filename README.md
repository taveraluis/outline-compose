# Outline Community with Docker Compose

A self-hosted Outline workspace with PostgreSQL, Redis, local attachment storage, and Dex for OpenID Connect sign-in. Caddy routes the web app, the built-in MCP endpoint and Dex through one HTTPS origin. Caddy publishes HTTP port 8312 on all host IPv4 interfaces, including LAN and Tailscale. Restrict access with host or network firewall rules and use the configured HTTPS origin for sign-in.

## Deploy

1. Install Docker Compose, Python 3.9 or later, and `htpasswd` with bcrypt support (Apache tools).
2. Choose a stable HTTPS origin with no path or trailing slash. Run:

   ```sh
   python3 init.py https://outline.example.com owner@example.com 'Workspace owner'
   docker compose config --quiet
   docker compose up -d --wait
   ```

   The initializer prompts for a Dex password and writes `.env` and `dex.local.yaml` with mode 0600. Use a strong unique password. The optional `--generate-password` saves a random password to `.outline-admin-password`, also mode 0600. Store it in a password manager and remove the plaintext copy when you have verified access.
3. Terminate TLS in front of `http://127.0.0.1:8312` on the Compose host. Preserve the external host and route the entire origin, including `/dex/`, `/auth/`, WebSockets and `/mcp`. For private Tailscale access, choose the machine's HTTPS tailnet hostname in step 2 and run `tailscale serve --bg --https=443 http://127.0.0.1:8312`. Tailscale Serve must be enabled in the tailnet.
4. Open the HTTPS URL and select **Outline account**. Sign in with the Dex email and password from step 2. The first login creates the workspace and administrator. Create a collection for shared knowledge and keep public sharing disabled for private material. Additional local users can be added to `staticPasswords` in the Dex configuration with unique bcrypt hashes and stable user IDs.

This setup handles sign-in through Dex. Add SMTP separately if you need outgoing email. Keep local configuration, data and credentials outside Git.

## Connect the agents

The built-in Streamable HTTP MCP endpoint is `https://outline.example.com/mcp`. Verify MCP is enabled under **Settings → Workspace → AI**. Choose read-only access for retrieval and grant document creation or editing explicitly when needed.

- **Codex** — Run `codex mcp add outline --url https://outline.example.com/mcp`, then authorize Outline when prompted. If needed, run `codex mcp login outline`. Start a new Codex session and confirm it can search for a known document.
- **Hermes Agent** — Configure `mcp_servers.outline` in the intended profile with `url` set to the endpoint. For unattended use, create an Outline API key with scope `read` and set the profile's private `OUTLINE_API_KEY` environment variable. Add `headers: { Authorization: "Bearer ${OUTLINE_API_KEY}" }` to the server config. Check discovery with the Hermes MCP CLI and start a new session.
- **ChatGPT** — In a workspace that supports custom MCP servers, add Outline under **Plugins → Add → Add custom MCP server** using OAuth over a reachable HTTPS endpoint. For a private deployment, use an [OpenAI Secure MCP Tunnel](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels) associated with the intended workspace. Verify tool discovery and search before enabling broader access. [ChatGPT workspace requirements](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt)

[Outline MCP documentation](https://docs.getoutline.com/s/guide/doc/mcp-6j9jtENNKL) · [Hermes MCP configuration reference](https://github.com/NousResearch/hermes-agent/blob/main/website/docs/reference/mcp-config-reference.md)

## Operate

- Use `docker compose ps` and `docker compose logs --tail=100 outline dex` to check startup. The proxy health endpoint is `http://127.0.0.1:8312/_health`.
- Back up the PostgreSQL database, attachment volume, Dex state, and private configuration before upgrading. Save a consistent copy by stopping application writes during the backup. Test restoration on a separate stack. Preserve the secrets and Dex user IDs across restores.
- `docker compose down` stops the stack and retains named volumes. Removing volumes deletes persisted data.
- Review the [Outline release notes](https://github.com/outline/outline/releases) and maintain image pins deliberately.
