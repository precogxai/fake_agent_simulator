### Running the Web UI

1. Ensure all dependencies are installed:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the Streamlit app from your terminal:
   ```bash
   streamlit run app.py
   ```
3. Open the provided URL in your browser.

### What You Can Do
- **Scenario Runner**: Replay prebuilt telemetry scenarios from `./scenarios`.
- **Interactive Agent**: Chat with a dummy Bank Support Bot or Real Estate Scheduler and send telemetry on each message.

### Environment Variables
- `PRECOGX_API_KEY` - API key for telemetry ingestion
- `PRECOGX_API_URL` - Base API URL (e.g. `http://localhost:8000`)
