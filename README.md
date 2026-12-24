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
- **Hermes Agent** — Configure `mcp_servers.outline` in the intended profile with `url` set to the endpoint. For unattended retrieval, create a separate Outline API key per profile with scope `read` and set the profile's private `OUTLINE_API_KEY` environment variable. Add `headers: { Authorization: "Bearer ${OUTLINE_API_KEY}" }` to the server config. Check discovery with the Hermes MCP CLI and start a new session.
- **ChatGPT** — In a workspace that supports custom MCP servers, add Outline under **Plugins → Add → Add custom MCP server** using OAuth over a reachable HTTPS endpoint. For a private deployment, use an [OpenAI Secure MCP Tunnel](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels) associated with the intended workspace. Verify tool discovery and search before enabling broader access. [ChatGPT workspace requirements](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt)

[Outline MCP documentation](https://docs.getoutline.com/s/guide/doc/mcp-6j9jtENNKL) · [Hermes MCP configuration reference](https://github.com/NousResearch/hermes-agent/blob/main/website/docs/reference/mcp-config-reference.md)

### Use Outline as shared project memory

Create a dedicated knowledge collection with public sharing disabled. In **Settings → Workspace → AI → Custom instructions**, name the collection and give agents the workflow below. Include the same requirements in Codex’s global `AGENTS.md` and each Hermes profile’s `SOUL.md` so clients know to consult Outline before the first tool call. Keep deployment-specific details in the private collection.

1. Search with `list_documents` by repository or service name and `fetch` the relevant architecture and decisions before starting. Check the collection tree if search misses a page. Verify facts against the code and running services.
2. Use Vikunja for projects, priorities, deadlines, assignments, recurring work and status. For actionable work, search for an existing task before creating one. Mark it in progress and record blockers. Simple questions need no task.
3. Keep GitHub current with every change, including configuration and documentation. Test and push the reviewed changes through the repository’s branch or PR process. Update related bugs, issues, PRs and releases. Use GitHub Projects only for an established collaboration or by request. Avoid duplicate boards.
4. Deploy with Docker Compose. Verify local web services over HTTPS through Tailscale Serve. The operator manages public Cloudflare Tunnels manually. Give the operator the required hostname and origin without modifying tunnels or DNS.
5. Document architecture and dated decisions in Outline, including rationale, deployment, validation, rollback and GitHub references. Fetch the latest copy and patch the relevant section. Create a page only when none exists. Read it back.
6. Link the verified GitHub and Outline evidence in Vikunja, then complete the task. If a required sync fails, keep the task open, preserve a redacted pending update and report the gap.

Configure the Vikunja MCP endpoint separately for each client. Keep authentication in a secret store. Limit the exposed tools to the project lookups and task operations the agent needs. Verify that the client can find and read an existing task.

For agents that maintain documentation, grant `read`, `/api/documents.create` and `/api/documents.update` on separate keys. These scopes limit actions across documents the key owner can access. Use an account with restricted collection membership when stronger isolation is needed. Keep keys outside Git.

After changing settings or credentials, reconnect each client. Run `hermes mcp test outline` (or `hermes -p PROFILE mcp test outline`) to check discovery. In a fresh session, ask for a known project decision without naming the tool. Confirm the agent retrieves and cites the right page. For a writer, verify a real documentation change by fetching the saved text and checking that unrelated sections remain intact.

## Operate

- Use `docker compose ps` and `docker compose logs --tail=100 outline dex` to check startup. The proxy health endpoint is `http://127.0.0.1:8312/_health`.
- Back up the PostgreSQL database, attachment volume, Dex state, and private configuration before upgrading. Save a consistent copy by stopping application writes during the backup. Test restoration on a separate stack. Preserve the secrets and Dex user IDs across restores.
- `docker compose down` stops the stack and retains named volumes. Removing volumes deletes persisted data.
- Review the [Outline release notes](https://github.com/outline/outline/releases) and maintain image pins deliberately.

## Knowledge base navigation

Install [outline-organize](skills/outline-organize/SKILL.md) by copying its directory into the Codex skills directory and each participating Hermes profile’s skills directory. Refresh those copies after updates and verify discovery in a fresh session. The skill uses the existing Outline connection.

For source-based knowledge work, copy [llm-wiki](skills/llm-wiki/SKILL.md) alongside outline-organize in Codex, including its agents directory. Invoke it explicitly with `$llm-wiki audit the deployment notes for stale claims` or `$llm-wiki ingest this release note into the existing project page`. Audits are read-only. Removing the skill leaves the stored notes intact.

Include this guidance in the shared workflow, workspace MCP instructions and participating client instructions.

> Use outline-organize when maintaining Outline. Check the collection tree first. Patch the canonical project page or nest new pages under the relevant area or project. Link them from the parent, keep Start Here and the directory current, and verify navigation. Preserve history and avoid empty pages.

Use the Outline move action for existing documents so links and revisions survive. Roll back by restoring the prior parents and instructions and removing the installed skill copies. Preserve new content before retiring any index.
