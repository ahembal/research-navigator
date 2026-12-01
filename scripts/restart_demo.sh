#!/usr/bin/env bash
# Fresh demo: stop the service, clear proposals, start it again on hypha.aicell.io (public), and
# print the commands to reconnect Claude Code. Addresses change on every restart.
set -e
cd "$(dirname "$0")/.."
PY="${HACKATHON_PYTHON:-python3}"   # needs hypha-rpc and pydantic
for p in $(pgrep -f "src/consortium_[s]ervice.py" || true); do kill "$p"; done
sleep 1
rm -f hackathon-state/proposals-*.json
HYPHA_VISIBILITY=public nohup "$PY" src/consortium_service.py > hackathon-state.log 2>&1 &
for i in $(seq 1 40); do grep -q "^eric-hub" hackathon-state.log 2>/dev/null && break; sleep 1; done
head -1 hackathon-state.log
echo; echo "Reconnect Claude Code:"
for s in eric-hub node-sweden node-france node-czech-republic; do
  u=$(python3 -c "import json;print(json.load(open('hackathon-state/mcp-urls.json'))['$s'])")
  echo "claude mcp remove $s 2>/dev/null; claude mcp add --transport http $s $u"
done
