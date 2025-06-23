import os
import streamlit as st
from simulator import Simulator
import glob
import httpx
import time

st.title("🚀 PrecogX Fake Agent Simulator")
st.write("Select a simulation scenario, enter your API key, and click 'Run Simulation' to generate telemetry and test the PrecogX platform.")

# Scan for scenario files
def get_scenarios():
    scenario_files = glob.glob("./scenarios/*.yml") + glob.glob("./scenarios/*.yaml") + glob.glob("./scenarios/*.json")
    return scenario_files

scenarios = get_scenarios()

if not scenarios:
    st.error("No scenario files found in ./scenarios/. Please add .yml, .yaml, or .json files.")
else:
    scenario = st.selectbox("Select a scenario file", scenarios)

    # API Key input
    default_api_key = os.environ.get("PRECOGX_API_KEY", "")
    api_key = st.text_input("PrecogX API Key", value=default_api_key, type="password")

    # Improved default endpoint for local dev
    default_api_endpoint = "http://localhost:8000/api/v1/telemetry/ingest"
    api_endpoint = st.text_input("PrecogX API Endpoint", value=default_api_endpoint)

    # Test Connection button
    if st.button("Test Connection"):
        if not api_key:
            st.error("Please enter your PrecogX API Key.")
        else:
            try:
                resp = httpx.post(api_endpoint, headers={"x-api-key": api_key, "Content-Type": "application/json"}, json={"test": "ping"}, timeout=5)
                st.success(f"Connection successful! Status code: {resp.status_code}")
            except Exception as e:
                st.error(f"Connection failed: {e}")

    # Run Simulation button with live status
    if st.button("Run Simulation"):
        if not api_key:
            st.error("Please enter your PrecogX API Key.")
        else:
            status_box = st.empty()
            try:
                # Patch Simulator to yield status updates
                def run_with_status(sim):
                    yield f"[Simulator] Starting scenario for agent: {sim.agent_id}"
                    for idx, step in enumerate(sim.steps, 1):
                        payload = sim._build_payload(step)
                        headers = {"x-api-key": sim.api_key}
                        try:
                            resp = sim.client.post(sim.api_endpoint, json=payload, headers=headers, timeout=10)
                            status = f"Sent (HTTP {resp.status_code})"
                        except Exception as e:
                            status = f"Failed to send: {e}"
                        yield f"Step {idx}: {step.get('description', 'Simulating agent step...')} {status}"
                        time.sleep(step.get("delay", sim.delay))
                    yield "[Simulator] Scenario complete."
                sim = Simulator(config_path=scenario, api_key=api_key, api_endpoint=api_endpoint)
                for msg in run_with_status(sim):
                    status_box.info(msg)
                st.success("Simulation complete!")
                st.markdown("[View results in PrecogX Dashboard](https://your-precogx-instance.com/dashboard/detections)")
            except Exception as e:
                st.error(f"Simulation failed: {e}") 