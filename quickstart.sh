#!/usr/bin/env bash
# FeedOracle x Claude Managed Agents - Quickstart (bash + curl)
# Usage: export ANTHROPIC_API_KEY="sk-ant-..." && bash quickstart.sh
set -euo pipefail
: "${ANTHROPIC_API_KEY:?Set ANTHROPIC_API_KEY first}"
API="https://api.anthropic.com/v1"
HDR=(-H "x-api-key: $ANTHROPIC_API_KEY" -H "anthropic-version: 2023-06-01" -H "anthropic-beta: managed-agents-2026-04-01" -H "content-type: application/json")
echo "FeedOracle x Claude Managed Agents"
echo "1/4 Creating agent..."
agent=$(curl -sS --fail-with-body "$API/agents" "${HDR[@]}" -d '{"name":"FeedOracle Compliance Agent","model":"claude-sonnet-4-6","system":"You are the FeedOracle Compliance Agent for MiCA/DORA compliance.","tools":[{"type":"agent_toolset_20260401"}],"mcp_servers":[{"type":"url","url":"https://feedoracle.io/mcp/","name":"feedoracle-compliance"},{"type":"url","url":"https://feedoracle.io/mcp/risk/sse","name":"feedoracle-risk"},{"type":"url","url":"https://feedoracle.io/mcp/macro/sse","name":"feedoracle-macro"},{"type":"url","url":"https://feedoracle.io/guard/mcp/","name":"feedoracle-agentguard"},{"type":"url","url":"https://tooloracle.io/btc/mcp/","name":"tooloracle-btc"}]}')
AGENT_ID=$(jq -er '.id' <<<"$agent")
echo "  Agent: $AGENT_ID"
echo "2/4 Creating environment..."
env=$(curl -sS --fail-with-body "$API/environments" "${HDR[@]}" -d '{"name":"feedoracle-env","config":{"type":"cloud","networking":{"type":"unrestricted"}}}')
ENV_ID=$(jq -er '.id' <<<"$env")
echo "  Env: $ENV_ID"
echo "3/4 Starting session..."
session=$(curl -sS --fail-with-body "$API/sessions" "${HDR[@]}" -d "{\"agent\":\"$AGENT_ID\",\"environment_id\":\"$ENV_ID\",\"title\":\"MiCA compliance check\"}")
SESSION_ID=$(jq -er '.id' <<<"$session")
echo "  Session: $SESSION_ID"
echo "4/4 Running compliance query..."
curl -sS --fail-with-body "$API/sessions/$SESSION_ID/events" "${HDR[@]}" -d '{"events":[{"type":"user.message","content":[{"type":"text","text":"Run a full MiCA compliance pre-flight for USDC. Generate a signed evidence pack."}]}]}' >/dev/null
while IFS= read -r line; do
  [[ $line == data:* ]] || continue
  json=${line#data: }
  case $(jq -r '.type' <<<"$json" 2>/dev/null) in
    agent.message) jq -j '.content[]? | select(.type == "text") | .text' <<<"$json" 2>/dev/null;;
    agent.tool_use) printf '\n  [Tool: %s]\n' "$(jq -r '.name' <<<"$json" 2>/dev/null)";;
    session.status_idle) printf '\nAgent finished.\n'; break;;
  esac
done < <(curl -sS -N --fail-with-body "$API/sessions/$SESSION_ID/stream" "${HDR[@]}" -H "Accept: text/event-stream")
echo "Agent: $AGENT_ID | Env: $ENV_ID | Session: $SESSION_ID"
