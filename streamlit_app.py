"""
Streamlit UI for testing the API Gateway interactively.

Lets you pick an HTTP method, endpoint path, API key, and (for POST/PUT)
a JSON body, then sends the request straight to the running gateway and
displays the response — status code, latency, headers, and body.

Run with (gateway + backend services must already be running via run_local.sh):
    streamlit run streamlit_app.py
"""

import json
import time
import requests
import streamlit as st

st.set_page_config(page_title="API Gateway Tester", page_icon="🚪", layout="centered")

st.title("🚪 API Gateway — Request Tester")
st.caption("Send test requests to your running API Gateway and inspect the response.")

# ---------------------------------------------------------------------------
# Sidebar: connection settings
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Settings")
    gateway_url = st.text_input("Gateway base URL", value="http://localhost:8000")
    api_key = st.text_input("API Key", value="demo-key-123")
    st.divider()
    st.markdown("**Quick reference**")
    st.code(
        "GET  /api/users/\n"
        "GET  /api/orders/\n"
        "GET  /api/products/\n"
        "POST /api/products/  (with JSON body)\n"
        "GET  /gateway/health\n"
        "GET  /gateway/logs\n"
        "GET  /gateway/services",
        language="text",
    )

# ---------------------------------------------------------------------------
# Request builder
# ---------------------------------------------------------------------------
col1, col2 = st.columns([1, 3])
with col1:
    method = st.selectbox("Method", ["GET", "POST", "PUT", "PATCH", "DELETE"])
with col2:
    path = st.text_input("Path", value="/api/users/", placeholder="/api/users/")

send_key_header = st.checkbox("Include X-API-Key header", value=True)

body_text = ""
if method in ("POST", "PUT", "PATCH"):
    body_text = st.text_area(
        "JSON body",
        value='{\n  "name": "New Item"\n}',
        height=120,
        help="Must be valid JSON. Leave empty for no body.",
    )

send_clicked = st.button("Send Request", type="primary")

# ---------------------------------------------------------------------------
# Send request & display response
# ---------------------------------------------------------------------------
if send_clicked:
    headers = {}
    if send_key_header and api_key:
        headers["X-API-Key"] = api_key

    payload = None
    body_error = None
    if body_text.strip():
        try:
            payload = json.loads(body_text)
        except json.JSONDecodeError as e:
            body_error = str(e)

    if body_error:
        st.error(f"Invalid JSON body: {body_error}")
    else:
        url = gateway_url.rstrip("/") + path
        try:
            start = time.monotonic()
            resp = requests.request(
                method, url, headers=headers,
                json=payload if payload is not None else None,
                timeout=15,
            )
            latency_ms = (time.monotonic() - start) * 1000

            # Status code with color coding
            if 200 <= resp.status_code < 300:
                st.success(f"Status: {resp.status_code} {resp.reason}")
            elif resp.status_code == 401:
                st.warning(f"Status: {resp.status_code} {resp.reason} — Authentication failed")
            elif resp.status_code == 429:
                st.warning(f"Status: {resp.status_code} {resp.reason} — Rate limit exceeded")
            elif resp.status_code == 404:
                st.error(f"Status: {resp.status_code} {resp.reason} — Route not found")
            elif resp.status_code >= 500:
                st.error(f"Status: {resp.status_code} {resp.reason} — Backend/upstream error")
            else:
                st.info(f"Status: {resp.status_code} {resp.reason}")

            st.metric("Latency", f"{latency_ms:.1f} ms")

            st.subheader("Response body")
            try:
                st.json(resp.json())
            except ValueError:
                st.code(resp.text or "(empty response)")

            with st.expander("Response headers"):
                st.json(dict(resp.headers))

        except requests.exceptions.ConnectionError:
            st.error(
                f"Could not connect to {url}. "
                "Make sure the gateway is running (`./run_local.sh`) and the URL above is correct."
            )
        except requests.exceptions.Timeout:
            st.error("Request timed out after 15 seconds.")
        except Exception as e:
            st.error(f"Unexpected error: {e}")

# ---------------------------------------------------------------------------
# Footer: quick links to gateway introspection endpoints
# ---------------------------------------------------------------------------
st.divider()
st.caption("Tip: try `/gateway/health`, `/gateway/logs`, or `/gateway/services` with GET to inspect the gateway itself.")