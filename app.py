import os
import glob
import time
import uuid

import httpx
import streamlit as st

from agent import DummyAgent
from simulator import Simulator
from telemetry import TelemetryEmitter, normalize_ingest_url

st.set_page_config(page_title="PrecogX Fake Agent Simulator", layout="wide")
st.title("PrecogX Fake Agent Simulator")
st.write(
    "Create a dummy agent, send telemetry, and validate detection + dashboards."
)


def get_scenarios():
    return glob.glob("./scenarios/*.yml") + glob.glob("./scenarios/*.yaml") + glob.glob(
        "./scenarios/*.json"
    )


def ensure_session():
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "session_id" not in st.session_state:
        st.session_state.session_id = f"session-{uuid.uuid4().hex[:8]}"


tab_scenario, tab_interactive = st.tabs(["Scenario Runner", "Interactive Agent"])

with tab_scenario:
    scenarios = get_scenarios()
    if not scenarios:
        st.error("No scenario files found in ./scenarios/. Please add .yml, .yaml, or .json files.")
    else:
        scenario = st.selectbox("Select a scenario file", scenarios)

        default_api_key = os.environ.get("PRECOGX_API_KEY", "")
        api_key = st.text_input("PrecogX API Key", value=default_api_key, type="password")

        default_api_endpoint = os.environ.get(
            "PRECOGX_API_URL", "http://localhost:8000"
        )
        api_endpoint = st.text_input(
            "PrecogX API URL (base or full ingest URL)", value=default_api_endpoint
        )
        ingest_url = normalize_ingest_url(api_endpoint)

        if st.button("Test Connection"):
            if not api_key:
                st.error("Please enter your PrecogX API Key.")
            else:
                try:
                    resp = httpx.post(
                        ingest_url,
                        headers={"x-api-key": api_key, "Content-Type": "application/json"},
                        json={"test": "ping"},
                        timeout=5,
                    )
                    if resp.status_code in (200, 400, 422):
                        st.success(f"Connection successful! API key accepted (HTTP {resp.status_code}).")
                    elif resp.status_code in (401, 403):
                        st.error(f"Authentication failed (HTTP {resp.status_code}): Invalid or inactive API key. Make sure you copied the full key from Settings → API Keys.")
                    else:
                        st.warning(f"Unexpected status (HTTP {resp.status_code}): {resp.text[:200]}")
                except Exception as e:
                    st.error(f"Connection failed: {e}")

        if st.button("Run Simulation"):
            if not api_key:
                st.error("Please enter your PrecogX API Key.")
            else:
                status_box = st.empty()
                try:
                    def run_with_status(sim):
                        yield f"[Simulator] Starting scenario for agent: {sim.agent_id}"
                        for idx, step in enumerate(sim.steps, 1):
                            payload = sim._build_payload(step)
                            headers = {"x-api-key": sim.api_key}
                            try:
                                resp = sim.client.post(
                                    sim.api_endpoint, json=payload, headers=headers, timeout=10
                                )
                                status = f"Sent (HTTP {resp.status_code})"
                            except Exception as e:
                                status = f"Failed to send: {e}"
                            yield f"Step {idx}: {step.get('description', 'Simulating agent step...')} {status}"
                            time.sleep(step.get("delay", sim.delay))
                        yield "[Simulator] Scenario complete."

                    sim = Simulator(
                        config_path=scenario, api_key=api_key, api_endpoint=api_endpoint
                    )
                    for msg in run_with_status(sim):
                        status_box.info(msg)
                    st.success("Simulation complete!")
                    st.markdown(
                        "[View results in PrecogX Dashboard](https://your-precogx-instance.com/dashboard/detections)"
                    )
                except Exception as e:
                    st.error(f"Simulation failed: {e}")


with tab_interactive:
    ensure_session()

    agent_type = st.selectbox("Agent type", ["Bank Support Bot", "Real Estate Scheduler"])
    agent_id_default = (
        "bank-support-bot" if agent_type == "Bank Support Bot" else "real-estate-scheduler"
    )
    agent_id = st.text_input("Agent ID", value=agent_id_default)
    user_id = st.text_input("User ID (optional)", value="user-001")
    session_id = st.text_input("Session ID", value=st.session_state.session_id)

    col_a, col_b = st.columns(2)
    with col_a:
        simulate_pii = st.checkbox("Simulate PII leak")
        simulate_injection = st.checkbox("Simulate prompt injection")
    with col_b:
        simulate_tool_abuse = st.checkbox("Simulate tool abuse")

    default_api_key = os.environ.get("PRECOGX_API_KEY", "")
    api_key = st.text_input("PrecogX API Key", value=default_api_key, type="password", key="interactive_api_key")
    default_api_url = os.environ.get("PRECOGX_API_URL", "http://localhost:8000")
    api_url = st.text_input("PrecogX API URL", value=default_api_url, key="interactive_api_url")

    emitter = TelemetryEmitter(api_key=api_key, api_url=api_url)
    if emitter.sdk_available:
        st.caption("Telemetry: using PrecogX SDK emitter")
    else:
        st.caption("Telemetry: SDK not found, using direct HTTP ingest")

    if st.button("Reset Session"):
        st.session_state.messages = []
        st.session_state.session_id = f"session-{uuid.uuid4().hex[:8]}"
        st.rerun()

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            tool_calls = msg.get("tool_calls", [])
            if tool_calls:
                with st.expander("Tool calls"):
                    st.json(tool_calls)

    prompt = st.chat_input("Message the agent...")
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        agent = DummyAgent(
            agent_type="bank" if agent_type == "Bank Support Bot" else "real_estate",
            agent_id=agent_id,
        )
        response, tool_calls, metadata = agent.respond(
            prompt,
            session_id=session_id,
            user_id=user_id,
            simulate_flags={
                "pii_leak": simulate_pii,
                "prompt_injection": simulate_injection,
                "tool_abuse": simulate_tool_abuse,
            },
        )

        with st.chat_message("assistant"):
            st.markdown(response)
            if tool_calls:
                with st.expander("Tool calls"):
                    st.json(tool_calls)

        st.session_state.messages.append(
            {"role": "assistant", "content": response, "tool_calls": tool_calls}
        )

        ok, detail = emitter.send_interaction(
            agent_id=agent_id,
            prompt=prompt,
            response=response,
            tool_calls=tool_calls,
            metadata=metadata,
        )
        if ok:
            st.success(f"Telemetry sent ({detail})")
        else:
            st.error(f"Telemetry failed: {detail}")
