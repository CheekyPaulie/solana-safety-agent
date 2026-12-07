#!/usr/bin/env bash
# Install the official CoinGecko Agent SKILL and print the MCP setup.
# The repo already ships .mcp.json (keyless MCP URLs); this is for the
# agent-side install on your own machine.
set -euo pipefail

if ! command -v npx >/dev/null 2>&1; then
  echo "npx not found — install Node.js first: https://nodejs.org"
  exit 1
fi

echo "Installing CoinGecko Agent SKILL (coingecko/skills)..."
npx skills add coingecko/skills -g -y

cat <<'EOF'

SKILL installed. MCP servers (also in this repo's .mcp.json):

  Claude Code (keyless):
    claude mcp add --transport http coingecko https://mcp.api.coingecko.com/mcp
    claude mcp add --transport http coingecko-docs https://docs.coingecko.com/mcp

  With an API key, use the pro URL instead and authenticate with /mcp:
    claude mcp add --transport http coingecko https://mcp.pro-api.coingecko.com/mcp

  Codex (keyless):
    codex mcp add coingecko -- npx -y mcp-remote https://mcp.api.coingecko.com/mcp

Docs: https://docs.coingecko.com/ai-integration/agent-skill.md
      https://docs.coingecko.com/ai-integration/mcp-server.md
EOF
