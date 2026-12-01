#!/usr/bin/env bash
# Run one of the two demo agents with Claude Code against the current services.
#   scripts/agent.sh research "question"     the Research agent (agent/navigator.md)
#   scripts/agent.sh infrastructure           the Infrastructure agent (agent/infrastructure_agent.md): handles gap reports
set -e
cd "$(dirname "$0")/.."
C="${CLAUDE_BIN:-$HOME/.vscode/extensions/anthropic.claude-code-2.1.332-linux-x64/resources/native-binary/claude}"
CFG=$(mktemp --suffix=.json)
python3 -c "import json;u=json.load(open('hackathon-state/mcp-urls.json'));json.dump({'mcpServers':{k:{'type':'http','url':v} for k,v in u.items()}},open('$CFG','w'))"
NODES="mcp__eric-hub mcp__node-sweden mcp__node-france mcp__node-czech-republic"
if [ "$1" = "infrastructure" ]; then
  "$C" -p "Handle the waiting gap reports on the hub. Today is $(date +%F)." --mcp-config "$CFG" --strict-mcp-config \
    --append-system-prompt "$(cat agent/infrastructure_agent.md)" --allowedTools "$NODES WebFetch WebSearch" < /dev/null
else
  "$C" -p "$2" --mcp-config "$CFG" --strict-mcp-config \
    --append-system-prompt "$(cat agent/navigator.md)" --allowedTools "$NODES" < /dev/null
fi
