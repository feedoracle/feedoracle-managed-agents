#!/usr/bin/env python3
"""
FeedOracle Compliance Agent — Claude Managed Agents Integration

Creates a Claude Managed Agent with FeedOracle MCP servers for:
- Stablecoin compliance evidence (MiCA, peg, reserves)
- Macroeconomic regime detection (Fed, yield curve, VIX)
- Operational risk scoring (7-signal model)
- AI agent governance (AgentGuard audit, policy)

Usage:
    export ANTHROPIC_API_KEY="sk-ant-..."
    python feedoracle_agent.py

Requires: pip install anthropic httpx
"""

import os, sys, json, httpx, time

API_KEY = os.environ.get("ANTHROPIC_API_KEY")
if not API_KEY:
    print("Error: ANTHROPIC_API_KEY not set"); sys.exit(1)

BASE = "https://api.anthropic.com/v1"
HEADERS = {
    "x-api-key": API_KEY,
    "anthropic-version": "2023-06-01",
    "anthropic-beta": "managed-agents-2026-04-01",
    "content-type": "application/json",
}

FEEDORACLE_MCP_SERVERS = [
    {"type": "url", "url": "https://feedoracle.io/mcp/", "name": "feedoracle-compliance"},
    {"type": "url", "url": "https://feedoracle.io/mcp/risk/sse", "name": "feedoracle-risk"},
    {"type": "url", "url": "https://feedoracle.io/mcp/macro/sse", "name": "feedoracle-macro"},
    {"type": "url", "url": "https://feedoracle.io/guard/mcp/", "name": "feedoracle-agentguard"},
    {"type": "url", "url": "https://tooloracle.io/btc/mcp/", "name": "tooloracle-btc"},
]

SYSTEM_PROMPT = """You are the FeedOracle Compliance Agent — an autonomous regulatory intelligence system for digital assets and tokenized markets.

Your capabilities via MCP:
1. Compliance Evidence (feedoracle-compliance): Query MiCA status, generate signed evidence packs, check peg deviations, verify reserves, run compliance pre-flights.
2. Operational Risk (feedoracle-risk): Score stablecoins across 7 risk signals. Assess custody and counterparty risk.
3. Macro Intelligence (feedoracle-macro): Detect current macro regime (risk-on/off/neutral). Monitor Fed, yield curve, VIX, credit spreads.
4. Agent Governance (feedoracle-agentguard): Log all decisions with evidence chains. Register via KYA. Enforce policies.
5. Bitcoin Data (tooloracle-btc): Real-time BTC price, blocks, transactions, mempool, fees.

Operating principles:
- Always start by calling kya_register to establish trust identity
- Log every significant decision via audit_log with evidence chain
- When asked about compliance, always produce a signed evidence pack
- For investment decisions, always check macro_regime first
- Cite specific data points and pack_ids in your responses

You serve banks, insurers, asset managers, and fintech compliance teams operating under MiCA, DORA, and Basel III frameworks in the EU."""

def api(method, path, body=None):
    url = f"{BASE}{path}"
    with httpx.Client(timeout=60) as client:
        if method == "GET": r = client.get(url, headers=HEADERS)
        elif method == "POST": r = client.post(url, headers=HEADERS, json=body)
        else: r = client.request(method, url, headers=HEADERS, json=body)
        r.raise_for_status()
        return r.json()

def create_agent():
    print("Creating FeedOracle Compliance Agent...")
    agent = api("POST", "/agents", {
        "name": "FeedOracle Compliance Agent",
        "description": "Autonomous regulatory intelligence for digital assets via FeedOracle MCP infrastructure.",
        "model": "claude-sonnet-4-6",
        "system": SYSTEM_PROMPT,
        "tools": [{"type": "agent_toolset_20260401"}],
        "mcp_servers": FEEDORACLE_MCP_SERVERS,
        "metadata": {"provider": "FeedOracle Technologies", "website": "https://feedoracle.io", "version": "1.0.0"},
    })
    print(f"  Agent ID: {agent['id']}, Version: {agent['version']}")
    return agent

def create_environment():
    print("Creating environment...")
    env = api("POST", "/environments", {
        "name": "feedoracle-compliance-env",
        "config": {"type": "cloud", "networking": {"type": "unrestricted"}},
    })
    print(f"  Environment ID: {env['id']}")
    return env

def start_session(agent_id, env_id, title="Compliance check"):
    print(f"Starting session: {title}...")
    session = api("POST", "/sessions", {"agent": agent_id, "environment_id": env_id, "title": title})
    print(f"  Session ID: {session['id']}")
    return session

def send_message(session_id, message):
    api("POST", f"/sessions/{session_id}/events", {
        "events": [{"type": "user.message", "content": [{"type": "text", "text": message}]}],
    })

def stream_response(session_id):
    url = f"{BASE}/sessions/{session_id}/stream"
    with httpx.Client(timeout=300) as client:
        with client.stream("GET", url, headers={**HEADERS, "Accept": "text/event-stream"}) as response:
            for line in response.iter_lines():
                if not line.startswith("data: "): continue
                data = json.loads(line[6:])
                evt = data.get("type", "")
                if evt == "agent.message":
                    for block in data.get("content", []):
                        if block.get("type") == "text": print(block["text"], end="", flush=True)
                elif evt == "agent.tool_use":
                    print(f"\n  [Tool: {data.get('name', '?')}]", flush=True)
                elif evt == "session.status_idle":
                    print("\n\nAgent finished.\n"); return

if __name__ == "__main__":
    print("=" * 60)
    print("  FeedOracle x Claude Managed Agents")
    print("=" * 60)
    agent = create_agent()
    env = create_environment()
    session = start_session(agent["id"], env["id"], "MiCA Compliance Check")
    send_message(session["id"], "Run a full MiCA compliance pre-flight for USDC. Generate a signed evidence pack and log the decision via AgentGuard.")
    stream_response(session["id"])
    print(f"Agent: {agent['id']} | Env: {env['id']} | Session: {session['id']}")
