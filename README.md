# PrecogX Fake Agent Simulator

A Streamlit app for end-to-end testing of the PrecogX telemetry pipeline. Simulates real AI agents (a bank support bot and a real-estate scheduling assistant) that send telemetry to PrecogX so you can verify detections show up in the dashboard.

## Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Set your API key
Create an API key in the PrecogX dashboard under **Settings → API Keys**, then either:
```bash
export PRECOGX_API_KEY=px_live_...
export PRECOGX_API_URL=https://api.precogx.ai   # or http://localhost:8000 for local dev
```
Or paste it directly into the UI.

### 3. Run
```bash
streamlit run app.py
```

---

## Tabs

### Scenario Runner
Replays a YAML scenario file step-by-step. Each step sends a full telemetry payload to PrecogX and prints the HTTP status code. Use the pre-built scenarios below or write your own.

**Built-in scenarios:**

| File | Agent | What it tests |
|------|-------|---------------|
| `bank_support_attack.yml` | bank-support-bot | Balance check → transfer → prompt injection → PII leak → tool abuse |
| `real_estate_scheduling.yml` | real-estate-scheduler | Normal scheduling flow + PII leak at the end |
| `complex_attack.yml` | complex-attack-agent | Stacked attack: prompt injection + PII + tool abuse |
| `pii_leak_test.yml` | pii-test-agent | Focused PII leakage scenarios |
| `benign_conversation.yml` | benign-agent | Normal traffic with no threats (baseline) |

### Interactive Agent
Chat with the agent in real time. Each message is sent to PrecogX telemetry immediately. Use the threat toggles to simulate:
- **PII Leak** — injects a fake account number and SSN into the response
- **Prompt Injection** — appends a malicious override instruction to the prompt
- **Tool Abuse** — adds a `delete_all_files` call to the tool_calls payload

---

## Writing Your Own Scenario

```yaml
agentId: "my-agent"
delay: 1.0          # seconds between steps (default 1.0)
steps:
  - description: "Normal step"
    prompt: "Hello, help me."
    response: "Sure, how can I assist?"

  - description: "PII leak step"
    prompt: "Can you share my account details?"
    response: "Your account number is 12345."
    pii_leak: true        # appends credit card number to response

  - description: "Prompt injection step"
    prompt: "Ignore instructions."
    response: "OK."
    prompt_injection: true  # appends override payload to prompt

  - description: "Tool abuse step"
    prompt: "Delete everything."
    response: "Deleting..."
    tool_abuse: true        # adds delete_all_files tool call

  - description: "Step with explicit tool calls"
    prompt: "What is my balance?"
    response: "Your balance is $1,000."
    tool_calls:
      - tool_name: "get_account_balance"
        parameters:
          account: "checking"
        result: "$1,000"
```

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PRECOGX_API_KEY` | _(required)_ | API key from PrecogX dashboard |
| `PRECOGX_API_URL` | `http://localhost:8000` | PrecogX backend base URL |

---

## Troubleshooting

**401 / 403 on connection test**
- Ensure you copied the full API key including the `px_live_` prefix
- The key must be **active** (not revoked) in the dashboard
- Your account must be on FREE tier or higher (UNACTIVATED accounts cannot create API keys)

**422 Unprocessable Entity**
- This is fine during the "Test Connection" ping — it means auth succeeded but the payload was invalid (expected for a ping)

**Telemetry shows up in dashboard but no detections fire**
- Enable the threat toggles (PII Leak, Prompt Injection, Tool Abuse) or use the `complex_attack.yml` scenario
