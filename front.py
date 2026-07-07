# -*- coding: utf-8 -*-

import json
import os
import uuid
from typing import Dict, Any, Generator, Optional

import requests
import streamlit as st


st.set_page_config(
    page_title="Kundali Intelligence",
    page_icon="🔮",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@400;600;700&family=Plus+Jakarta+Sans:wght@300;400;500;600;700&display=swap');

@keyframes cosmicDrift {
    0%   { background-position: 0% 50%; }
    50%  { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}

@keyframes fadeIn {
    from { opacity: 0; transform: translateY(8px); }
    to   { opacity: 1; transform: translateY(0); }
}

@keyframes typing {
    0%, 80%, 100% { transform: scale(0); opacity: 0.3; }
    40%            { transform: scale(1); opacity: 1; }
}

html, body,
[data-testid="stAppViewContainer"],
[data-testid="stApp"] {
    background: linear-gradient(135deg, #FAF9F6 0%, #F0EEF8 25%, #F8F5EE 55%, #EEF5F3 80%, #FAF9F6 100%) !important;
    background-size: 400% 400% !important;
    animation: cosmicDrift 28s ease infinite !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    color: #1E293B !important;
}

/* ── Animated entry for main content ── */
[data-testid="stMainBlockContainer"] > div:first-child {
    animation: fadeIn 0.5s ease both;
}

/* ── Header ── */
.header-container {
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 1px solid rgba(0, 0, 0, 0.07);
    padding-bottom: 1rem;
    margin-bottom: 1.5rem;
}

.luxury-title {
    font-family: 'Cinzel', serif;
    background: linear-gradient(135deg, #1E293B 20%, #B89C72 60%, #7C6AF7 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    font-size: 2.2rem;
    font-weight: 700;
    letter-spacing: 0.05em;
}

.luxury-subtitle {
    font-size: 0.82rem;
    color: #64748B;
    text-transform: uppercase;
    letter-spacing: 0.14em;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #FFFFFF 0%, #F8F6FF 100%) !important;
    border-right: 1px solid rgba(0, 0, 0, 0.07) !important;
}

.sidebar-logo {
    font-family: 'Cinzel', serif;
    background: linear-gradient(135deg, #B89C72, #7C6AF7);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    font-size: 1.5rem;
    font-weight: 700;
    text-align: center;
    border-bottom: 1px solid rgba(0, 0, 0, 0.07);
    padding-bottom: 0.8rem;
    margin-bottom: 1.2rem;
    letter-spacing: 0.08em;
}

.sidebar-section-title {
    font-size: 0.74rem;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: #94A3B8;
    font-weight: 700;
    margin-top: 1.4rem;
    margin-bottom: 0.7rem;
    border-left: 2px solid #C5A880;
    padding-left: 0.5rem;
}

/* ── Cards ── */
.bloomberg-card {
    background: rgba(255, 255, 255, 0.82);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid rgba(184, 156, 114, 0.18);
    border-radius: 14px;
    padding: 1.2rem;
    box-shadow: 0 4px 24px -4px rgba(124, 106, 247, 0.08),
                0 1px 4px rgba(0, 0, 0, 0.04);
    transition: box-shadow 0.2s ease, transform 0.2s ease;
}

.bloomberg-card:hover {
    box-shadow: 0 8px 32px -4px rgba(124, 106, 247, 0.14),
                0 2px 8px rgba(0, 0, 0, 0.06);
    transform: translateY(-1px);
}

.bloomberg-label {
    font-size: 0.73rem;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: #94A3B8;
    font-weight: 600;
    margin-bottom: 0.35rem;
}

.bloomberg-value {
    font-family: 'Cinzel', serif;
    font-size: 1.25rem;
    font-weight: 600;
    color: #0F172A;
}

.bloomberg-subtitle {
    font-size: 0.78rem;
    color: #B89C72;
    margin-top: 0.1rem;
}

/* ── Stat metric cards ── */
.metric-card {
    background: rgba(255, 255, 255, 0.75);
    backdrop-filter: blur(10px);
    border: 1px solid rgba(184, 156, 114, 0.15);
    border-radius: 12px;
    padding: 1rem 1.2rem;
    text-align: center;
    box-shadow: 0 2px 12px rgba(124, 106, 247, 0.07);
}

.metric-label {
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: #94A3B8;
    font-weight: 600;
    margin-bottom: 0.4rem;
}

.metric-value {
    font-family: 'Cinzel', serif;
    font-size: 1.6rem;
    font-weight: 700;
    background: linear-gradient(135deg, #1E293B, #B89C72);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}

/* ── Status badges ── */
.status-badge {
    display: inline-block;
    padding: 0.2rem 0.65rem;
    border-radius: 20px;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.04em;
}

.badge-live {
    background-color: #ECFDF5;
    color: #059669;
    border: 1px solid #A7F3D0;
}

.badge-offline {
    background-color: #FEF2F2;
    color: #DC2626;
    border: 1px solid #FECACA;
}

.badge-local {
    background-color: #EEF2FF;
    color: #4F46E5;
    border: 1px solid #C7D2FE;
}

/* ── Chat messages ── */
div[data-testid="stChatMessage"] {
    border-radius: 14px !important;
    margin-bottom: 0.8rem !important;
    padding: 1rem 1.2rem !important;
    backdrop-filter: blur(8px) !important;
}

div[data-testid="stChatMessage"][data-test-user="user"] {
    background: rgba(248, 250, 252, 0.9) !important;
    border-left: 3px solid #B89C72 !important;
}

div[data-testid="stChatMessage"][data-test-user="assistant"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border-left: 3px solid #7C6AF7 !important;
    box-shadow: 0 2px 12px rgba(124, 106, 247, 0.07) !important;
}

/* ── Buttons ── */
div[data-testid="stButton"] > button {
    border-radius: 10px !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-weight: 600 !important;
    letter-spacing: 0.02em !important;
    transition: all 0.2s ease !important;
}

div[data-testid="stButton"] > button:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 4px 16px rgba(124, 106, 247, 0.18) !important;
}

/* ── Tabs ── */
div[data-testid="stTabs"] button {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-weight: 600 !important;
    font-size: 0.82rem !important;
    letter-spacing: 0.03em !important;
}

/* ── Divider ── */
.cosmic-divider {
    height: 1px;
    background: linear-gradient(90deg, transparent, #B89C72 30%, #7C6AF7 70%, transparent);
    margin: 1.5rem 0;
    opacity: 0.4;
}

/* ── Typing indicator ── */
.typing-indicator { display: flex; align-items: center; gap: 4px; padding: 0.5rem 0; }
.typing-dot {
    width: 6px; height: 6px;
    background-color: #B89C72;
    border-radius: 50%;
    animation: typing 1.4s infinite ease-in-out;
}
.typing-dot:nth-child(2) { animation-delay: 0.2s; }
.typing-dot:nth-child(3) { animation-delay: 0.4s; }

/* ── Form inputs ── */
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea {
    background: #FFFFFF !important;
    color: #1E293B !important;
    border: 1.5px solid rgba(184, 156, 114, 0.35) !important;
    border-radius: 10px !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-size: 0.9rem !important;
    padding: 0.55rem 0.85rem !important;
    box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05) !important;
    transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
}

[data-testid="stTextInput"] input:focus,
[data-testid="stTextArea"] textarea:focus {
    border-color: #7C6AF7 !important;
    box-shadow: 0 0 0 3px rgba(124, 106, 247, 0.12) !important;
    outline: none !important;
}

[data-testid="stTextInput"] input::placeholder,
[data-testid="stTextArea"] textarea::placeholder {
    color: #94A3B8 !important;
    opacity: 1 !important;
}

[data-testid="stTextInput"] label,
[data-testid="stTextArea"] label {
    color: #475569 !important;
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.03em !important;
}

/* ── Form submit button ── */
[data-testid="stForm"] [data-testid="stButton"] > button[kind="primaryFormSubmit"],
[data-testid="stForm"] button[type="submit"] {
    background: linear-gradient(135deg, #B89C72 0%, #7C6AF7 100%) !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 700 !important;
    font-size: 0.9rem !important;
    padding: 0.65rem 1.5rem !important;
    letter-spacing: 0.04em !important;
    box-shadow: 0 4px 16px rgba(124, 106, 247, 0.25) !important;
}

[data-testid="stForm"] [data-testid="stButton"] > button[kind="primaryFormSubmit"]:hover,
[data-testid="stForm"] button[type="submit"]:hover {
    box-shadow: 0 6px 24px rgba(124, 106, 247, 0.38) !important;
    transform: translateY(-1px) !important;
}

/* ── Chat input ── */
[data-testid="stChatInput"] textarea {
    background: #FFFFFF !important;
    color: #1E293B !important;
    border: 1.5px solid rgba(184, 156, 114, 0.35) !important;
    border-radius: 12px !important;
}

[data-testid="stChatInput"] textarea:focus {
    border-color: #7C6AF7 !important;
    box-shadow: 0 0 0 3px rgba(124, 106, 247, 0.12) !important;
}
</style>
""",
    unsafe_allow_html=True,
)


def _normalize_api_base() -> str:
    raw = os.getenv("KUNDALI_API_BASE", "http://localhost:8001").rstrip("/")
    return raw if raw.endswith("/api/v1") else f"{raw}/api/v1"


class BackendAPI:
    BASE_URL = _normalize_api_base()
    TIMEOUT = 90

    @staticmethod
    def _extract_error(exc: requests.exceptions.RequestException) -> str:
        if hasattr(exc, "response") and exc.response is not None:
            try:
                data = exc.response.json()
                if isinstance(data, dict):
                    if "detail" in data:
                        return str(data["detail"])
                    if "message" in data:
                        return str(data["message"])
            except Exception:
                pass
        return str(exc)

    @staticmethod
    @st.cache_data(ttl=600)
    def get_agents() -> Dict[str, Any]:
        url = f"{BackendAPI.BASE_URL}/agents"
        try:
            res = requests.get(url, timeout=10)
            if res.status_code != 200:
                return {}
            body = res.json()
            agents_list = body.get("data", {}).get("agents", [])
            safe_agents = {}
            for a in agents_list:
                key = a.get("id") or a.get("agent_id")
                if key:
                    safe_agents[key] = a
            return safe_agents
        except Exception:
            return {}

    @classmethod
    def generate_chart(cls, payload: Dict[str, Any]) -> Dict[str, Any]:
        url = f"{cls.BASE_URL}/generate-chart"
        try:
            res = requests.post(url, json=payload, timeout=cls.TIMEOUT)
            if res.status_code != 200:
                return {"status": "error", "message": cls._extract_error(
                    requests.exceptions.HTTPError(response=res)
                )}
            body = res.json()
            data = body.get("data", {})
            summary = data.get("summary", {})
            chart_data = data.get("chart_data") or data.get("context", {})
            if summary and chart_data:
                return {"status": "success", "summary": summary, "chart_data": chart_data}
            return {
                "status": "error",
                "message": "Invalid chart response contract. Expected data.summary and data.chart_data.",
            }
        except requests.exceptions.RequestException as exc:
            return {"status": "error", "message": cls._extract_error(exc)}

    @classmethod
    def stream_chat_message(
        cls, session_id: str, message: str, agent_id: Optional[str]
    ) -> Generator[str, None, None]:
        """
        POST /chat with stream=True and consume SSE line-by-line.
        Yields raw text chunks for `response_chunk` events so callers can
        pass this generator directly to st.write_stream().
        """
        url = f"{cls.BASE_URL}/chat"
        payload = {
            "session_id": session_id,
            "message":    message,
            "agent_id":   agent_id,
            "stream":     True,
        }
        try:
            with requests.post(
                url, json=payload, stream=True, timeout=cls.TIMEOUT
            ) as resp:
                resp.raise_for_status()
                pending_event: Optional[str] = None
                for raw_line in resp.iter_lines(decode_unicode=True):
                    if raw_line.startswith("event:"):
                        pending_event = raw_line[6:].strip()
                    elif raw_line.startswith("data:") and pending_event == "response_chunk":
                        data_str = raw_line[5:].strip()
                        if data_str:
                            try:
                                chunk = json.loads(data_str).get("content", "")
                                if chunk:
                                    yield chunk
                            except json.JSONDecodeError:
                                pass
                    elif raw_line.startswith("data:") and pending_event == "error":
                        data_str = raw_line[5:].strip()
                        if data_str:
                            try:
                                msg = json.loads(data_str).get("message", "An error occurred.")
                                yield f"\n\n*Error from server: {msg}*"
                            except json.JSONDecodeError:
                                pass
                    elif not raw_line:
                        pending_event = None  # blank line resets between SSE messages
        except Exception as exc:
            yield f"\n\n*Error: {cls._extract_error(exc) if hasattr(exc, 'response') else str(exc)}*"

    @classmethod
    def send_chat_message(cls, session_id: str, message: str, agent_id: Optional[str]) -> Dict[str, Any]:
        url = f"{cls.BASE_URL}/chat"
        payload = {"session_id": session_id, "message": message, "agent_id": agent_id}
        try:
            res = requests.post(url, json=payload, timeout=cls.TIMEOUT)
            if res.status_code != 200:
                return {"error": cls._extract_error(
                    requests.exceptions.HTTPError(response=res)
                )}
            data = res.json().get("data", {})
            return {"response": data.get("response") or "", "agent": data.get("agent")}
        except requests.exceptions.RequestException as exc:
            return {"error": cls._extract_error(exc)}


def get_agent_id(agent: Dict[str, Any]) -> str:
    return agent.get("id") or agent.get("agent_id") or "unknown"


@st.cache_data(ttl=60)
def backend_is_healthy() -> tuple[bool, str]:
    try:
        res = requests.get(f"{BackendAPI.BASE_URL}/health", timeout=2)
        if res.status_code == 200:
            return True, ""
        return False, f"Health returned HTTP {res.status_code}"
    except Exception as exc:
        return False, str(exc)


def init_state() -> None:
    if "astrologers" not in st.session_state or not st.session_state.astrologers:
        try:
            st.session_state.astrologers = BackendAPI.get_agents()
        except Exception:
            st.session_state.astrologers = {}

    st.session_state.agents_error = not st.session_state.astrologers

    defaults = {
        "session_id": f"sess_{uuid.uuid4().hex[:8]}",
        "app_stage": "onboarding",
        "engine_mode": "Live Backend (FastAPI)",
        "client_name": "",
        "dob": "",
        "tob": "",
        "place": "",
        "lat": "",
        "lon": "",
        "lang": "en",
        "astrology_context": None,
        "consulting_agent": None,
        "messages": [],
        "chart_summary": None,
        "chart_data": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def reset_profile() -> None:
    for key in ("astrology_context", "client_name", "dob", "tob", "place", "lat", "lon", "consulting_agent"):
        st.session_state[key] = None if key in ("astrology_context", "consulting_agent") else ""
    st.session_state.messages = []
    st.session_state.app_stage = "onboarding"
    st.session_state.session_id = f"sess_{uuid.uuid4().hex[:8]}"


def render_sidebar(healthy: bool = True) -> None:
    st.markdown('<div class="sidebar-logo">🔮 KUNDALI</div>', unsafe_allow_html=True)

    st.markdown('<div class="sidebar-section-title">Navigation</div>', unsafe_allow_html=True)
    if st.button("📊 Dashboard", use_container_width=True):
        if st.session_state.astrology_context:
            st.session_state.app_stage = "dashboard"
            st.rerun()
    if st.button("💬 Consultation", use_container_width=True):
        if st.session_state.astrology_context:
            st.session_state.app_stage = (
                "consultation" if st.session_state.consulting_agent else "agent_selection"
            )
            st.rerun()

    st.markdown('<div class="sidebar-section-title">Native Blueprint</div>', unsafe_allow_html=True)
    st.markdown(
        f"""
<div class="bloomberg-card">
  <div style="font-family:'Cinzel',serif;font-weight:700;color:#1E293B;font-size:1rem;">
    {st.session_state.client_name or 'Not Initialized'}
  </div>
  <div style="font-size:0.8rem;color:#64748B;margin-top:0.3rem;">
    DOB: {st.session_state.dob or '—'} &nbsp;|&nbsp; {st.session_state.tob or '—'}
  </div>
  <div style="font-size:0.8rem;color:#94A3B8;">{st.session_state.place or '—'}</div>
</div>
""",
        unsafe_allow_html=True,
    )

    status_class = "badge-live" if healthy else "badge-offline"
    status_text = "Online" if healthy else "Offline"

    st.markdown('<div class="sidebar-section-title">Session</div>', unsafe_allow_html=True)
    st.markdown(
        f"""
<div class="bloomberg-card" style="font-size:0.82rem;">
  <div style="display:flex;justify-content:space-between;align-items:center;">
    <span style="color:#94A3B8;">Session</span>
    <span style="font-family:monospace;font-size:0.75rem;">{st.session_state.session_id}</span>
  </div>
  <div style="display:flex;justify-content:space-between;align-items:center;margin-top:0.5rem;">
    <span style="color:#94A3B8;">Engine</span>
    <span class="status-badge badge-local">{st.session_state.engine_mode}</span>
  </div>
  <div style="display:flex;justify-content:space-between;align-items:center;margin-top:0.5rem;">
    <span style="color:#94A3B8;">Backend</span>
    <span class="status-badge {status_class}">{status_text}</span>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🔄 Reset Birth Profile", use_container_width=True):
        reset_profile()
        st.rerun()


def render_onboarding() -> None:
    st.markdown(
        """
<div style="text-align:center;margin-top:3rem;margin-bottom:2rem;animation:fadeIn 0.6s ease both;">
  <h1 class="luxury-title" style="font-size:3rem;">🔮 KUNDALI INTELLIGENCE</h1>
  <div class="luxury-subtitle" style="margin-top:0.5rem;">
    Vedic Astro-Mathematical Engine &amp; Cognitive Consultation Hub
  </div>
  <div class="cosmic-divider" style="max-width:360px;margin:1.2rem auto 0;"></div>
</div>
""",
        unsafe_allow_html=True,
    )

    _, c2, _ = st.columns([1, 1.6, 1])
    with c2:
        st.markdown('<div class="bloomberg-card">', unsafe_allow_html=True)
        with st.form("birth_details_form", clear_on_submit=False):
            client_name_input = st.text_input(
                "Native's Full Name",
                value=st.session_state.client_name,
                placeholder="e.g. Arjun Sharma",
            )
            cc1, cc2 = st.columns(2)
            with cc1:
                dob_input = st.text_input(
                    "Date of Birth (DD-MM-YYYY)",
                    value=st.session_state.dob,
                    placeholder="e.g. 15-08-1990",
                )
            with cc2:
                tob_input = st.text_input(
                    "Time of Birth (HH:MM)",
                    value=st.session_state.tob,
                    placeholder="e.g. 10:30",
                )
            place_input = st.text_input(
                "Place of Birth",
                value=st.session_state.place,
                placeholder="e.g. Mumbai, India",
            )
            with st.expander("📍 Precise Coordinates (Optional — overrides geocoding)"):
                lc1, lc2 = st.columns(2)
                with lc1:
                    lat_input = st.text_input(
                        "Latitude",
                        value=st.session_state.lat,
                        placeholder="e.g. 19.0760",
                    )
                with lc2:
                    lon_input = st.text_input(
                        "Longitude",
                        value=st.session_state.lon,
                        placeholder="e.g. 72.8777",
                    )
            submit_btn = st.form_submit_button(
                "✦ Generate Kundali Intelligence", use_container_width=True
            )

            if submit_btn:
                has_coords = lat_input.strip() and lon_input.strip()
                location_ok = place_input.strip() or has_coords
                if not all([client_name_input.strip(), dob_input.strip(), tob_input.strip()]) or not location_ok:
                    st.error("Name, date, and time of birth are required. Provide either a place name or lat/lon coordinates.")
                else:
                    st.session_state.client_name = client_name_input.strip()
                    st.session_state.dob = dob_input.strip()
                    st.session_state.tob = tob_input.strip()
                    st.session_state.place = place_input.strip()
                    st.session_state.lat = lat_input.strip()
                    st.session_state.lon = lon_input.strip()
                    st.session_state.app_stage = "processing"
                    st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)


def render_processing() -> None:
    def _to_coord(v: str) -> Optional[float]:
        try:
            return float(v) if v and v.strip() else None
        except ValueError:
            return None

    with st.status("🌌 Initiating Vedic Astro-Engine...", expanded=True) as status:
        st.write("Fetching ephemeris data...")
        payload = {
            "session_id": st.session_state.session_id,
            "input_data": {
                "session_id": st.session_state.session_id,
                "name": st.session_state.client_name or None,
                "dob": st.session_state.dob,
                "tob": st.session_state.tob,
                "place": st.session_state.place,
                "lat": _to_coord(st.session_state.get("lat", "")),
                "lon": _to_coord(st.session_state.get("lon", "")),
                "lang": st.session_state.lang,
            },
        }
        st.write("Calculating planetary positions and Varga charts...")
        result = BackendAPI.generate_chart(payload)

        if result.get("status") == "success":
            status.update(label="✅ Natal Blueprint Generated!", state="complete", expanded=False)
            st.session_state.astrology_context = result
            st.session_state.app_stage = "dashboard"
            st.rerun()
        else:
            status.update(label="❌ Calculation Failed", state="error", expanded=True)
            st.error(result.get("message", "Chart generation failed."))
            if st.button("Retry Calculation", use_container_width=True):
                st.rerun()


def get_strength_label(degrees_decimal: float) -> str:
    deg = degrees_decimal % 30
    if deg < 6:
        return "Early — Building"
    if deg > 24:
        return "Late — Fading"
    return "Mature — Full"


def render_dashboard() -> None:
    astro_data = st.session_state.astrology_context or {}
    chart_data = astro_data.get("chart_data", {})
    summary = astro_data.get("summary", {})

    st.markdown(
        f"""
<div style="animation:fadeIn 0.5s ease both;margin-bottom:1.5rem;">
  <h1 class="luxury-title" style="font-size:2.6rem;">Vedic Astrology Engine</h1>
  <div class="luxury-subtitle">{st.session_state.client_name} — Natal Blueprint</div>
  <div class="cosmic-divider" style="max-width:480px;margin-top:0.8rem;"></div>
</div>
""",
        unsafe_allow_html=True,
    )

    # Extract panchang key elements (kalChakra-keyed lookup)
    _panch_elems = chart_data.get("panchang", {}).get("elements", [])
    _panch = {e.get("kalChakra", ""): e.get("name", "—") for e in _panch_elems if e.get("kalChakra")}
    _tithi_val = _panch.get("Tithi", "—")
    _nak_val   = _panch.get("Nakshatra", "—")
    _yoga_val  = _panch.get("Yoga", "—")

    metrics = [
        ("Sun Sign",  summary.get("sun_sign", "—")),
        ("Moon Sign", summary.get("moon_sign", "—")),
        ("Lagna",     summary.get("lagna", "—")),
        ("Tithi",     _tithi_val),
    ]
    st.markdown(
        '<div style="display:flex;gap:0.6rem;">'
        + "".join(
            f'<div class="metric-card" style="flex:1;">'
            f'<div class="metric-label">{label}</div>'
            f'<div class="metric-value">{value}</div></div>'
            for label, value in metrics
        )
        + "</div>",
        unsafe_allow_html=True,
    )

    # Secondary panchang row — Nakshatra + Yoga
    if _nak_val != "—" or _yoga_val != "—":
        st.markdown(
            '<div style="display:flex;gap:0.6rem;margin-top:0.6rem;">'
            + "".join(
                f'<div class="metric-card" style="flex:1;max-width:25%;">'
                f'<div class="metric-label">{label}</div>'
                f'<div class="metric-value" style="font-size:1.1rem;">{val}</div></div>'
                for label, val in [("Nakshatra", _nak_val), ("Yoga", _yoga_val)]
            )
            + "</div>",
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    tab_positions, tab_dashas, tab_charts, tab_ashtak, tab_panchang = st.tabs([
        "📊 Positions", "⏳ Dashas", "📈 Varga Charts", "🔢 Ashtakavarga", "🌅 Panchang",
    ])

    with tab_positions:
        planets = chart_data.get("birth_chart", {}).get("planets", [])
        if planets:
            # ── Tier 1: highlight cards for key planets ──
            key_names = ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]
            key_planets = {
                n: next((p for p in planets if n in (p.get("name") or "").lower()), None)
                for n in key_names
            }
            planet_cards: list[str] = []
            for name in ["sun", "moon", "jupiter", "saturn"]:
                p = key_planets.get(name)
                if p:
                    nak = p.get("nakshatra") or {}
                    sign = (p.get("rashi") or {}).get("name", "—")
                    nak_name = nak.get("name", "—")
                    retro = " ℞" if p.get("retrograde") else ""
                    planet_cards.append(
                        f'<div class="bloomberg-card" style="text-align:center;flex:1;">'
                        f'<div class="bloomberg-label">{name.capitalize()}{retro}</div>'
                        f'<div class="bloomberg-value">{sign}</div>'
                        f'<div class="bloomberg-subtitle">{nak_name}</div>'
                        f'</div>'
                    )
            if planet_cards:
                st.markdown(
                    '<div style="display:flex;gap:0.6rem;">' + "".join(planet_cards) + "</div>",
                    unsafe_allow_html=True,
                )
                st.markdown("<br>", unsafe_allow_html=True)

            # ── Tier 2: full planet table in expander ──
            with st.expander("Full Planetary Details", expanded=False):
                rows = []
                for p in planets:
                    nak = p.get("nakshatra") or {}
                    lon = p.get("longitude", 0)
                    rows.append({
                        "Planet":    str(p.get("name") or (p.get("planet") or "—").split("(")[0].strip()),
                        "R":         "℞" if p.get("retrograde") else "",
                        "Sign":      str((p.get("rashi") or {}).get("name", "—")),
                        "Degree":    f"{lon % 30:.2f}°",
                        "Nakshatra": str(nak.get("name", "—")),
                        "Pada":      str(nak.get("pada", "—")),
                        "Nak Lord":  str(nak.get("lord", "—")),
                        "Strength":  get_strength_label(lon),
                    })
                st.dataframe(rows, use_container_width=True, hide_index=True)
        else:
            st.info("Planetary data not available.")

    with tab_dashas:
        dasha_data = chart_data.get("dashas", {})
        active_now = dasha_data.get("active_now", {})
        vimshottari = dasha_data.get("vimshottari", [])

        if not vimshottari:
            st.info("Dasha data not available.")
        else:
            # ── Active chain breadcrumb ──
            if active_now:
                chain_parts = []
                for level, label in [
                    ("mahadasha", "MD"), ("antardasha", "AD"),
                    ("pratyantardasha", "PD"), ("sookshma", "SK"), ("prana", "PR"),
                ]:
                    lord = active_now.get(level)
                    if lord:
                        chain_parts.append(f"**{lord}** {label}")
                if chain_parts:
                    st.markdown(
                        f'<div class="bloomberg-card" style="margin-bottom:1rem;">'
                        f'<div class="bloomberg-label">Active Dasha Chain</div>'
                        f'<div style="font-size:0.9rem;color:#0F172A;margin-top:0.3rem;">'
                        f'{" → ".join(chain_parts)}</div></div>',
                        unsafe_allow_html=True,
                    )

            # ── Mahadasha table (all periods) ──
            maha_rows = [{
                "Mahadasha": d["lord"],
                "From":      d["start"][:10],
                "To":        d["end"][:10],
                "Years":     f"{d['years']:.2f}",
                "Status":    d.get("status", "—").upper(),
            } for d in vimshottari]
            st.subheader("Mahadasha Periods")
            st.dataframe(maha_rows, use_container_width=True, hide_index=True)

            # ── Antardashas: one expander per mahadasha ──
            st.subheader("Antardasha Breakdown")
            for maha in vimshottari:
                is_cur = maha.get("status") == "current"
                label = f"{'🟢 ' if is_cur else ''}{maha['lord']} MD  ({maha['start'][:10]} → {maha['end'][:10]})"
                with st.expander(label, expanded=is_cur):
                    ads = maha.get("antardashas", [])
                    if ads:
                        ad_rows = [{
                            "Antardasha": a["lord"],
                            "From":       a["start"][:10],
                            "To":         a["end"][:10],
                            "Duration":   f"{a['years']:.2f} yrs" if a["years"] >= 1 else f"{a['years']*12:.1f} mo",
                            "Status":     a.get("status", "—").upper(),
                        } for a in ads]
                        st.dataframe(ad_rows, use_container_width=True, hide_index=True)

                    # ── Pratyantardashas for current antardasha ──
                    if is_cur:
                        cur_ad = next((a for a in ads if a.get("status") == "current"), None)
                        if cur_ad and cur_ad.get("pratyantardashas"):
                            st.markdown(f"**Pratyantardasha within {cur_ad['lord']} AD**")
                            pad_rows = [{
                                "Pratyantar": p["lord"],
                                "From":   p["start"][:10],
                                "To":     p["end"][:10],
                                "Duration": (
                                    f"{p['years']:.3f} yrs" if p["years"] >= 0.083
                                    else f"{p['years']*365.25:.0f} days"
                                ),
                                "Status": p.get("status", "—").upper(),
                            } for p in cur_ad["pratyantardashas"]]
                            st.dataframe(pad_rows, use_container_width=True, hide_index=True)

                            # ── Sookshma for current pratyantardasha ──
                            cur_pad = next((p for p in cur_ad["pratyantardashas"] if p.get("status") == "current"), None)
                            if cur_pad and cur_pad.get("sookshmas"):
                                st.markdown(f"**Sookshma within {cur_pad['lord']} PD**")
                                sook_rows = [{
                                    "Sookshma": s["lord"],
                                    "From":   s["start"][:10],
                                    "To":     s["end"][:10],
                                    "Days":   s.get("days", "—"),
                                    "Status": s.get("status", "—").upper(),
                                } for s in cur_pad["sookshmas"]]
                                st.dataframe(sook_rows, use_container_width=True, hide_index=True)

                                # ── Prana for current sookshma ──
                                cur_sook = next((s for s in cur_pad["sookshmas"] if s.get("status") == "current"), None)
                                if cur_sook and cur_sook.get("pranas"):
                                    st.markdown(f"**Prana within {cur_sook['lord']} SK**")
                                    prana_rows = [{
                                        "Prana":  pr["lord"],
                                        "From":   pr["start"],
                                        "To":     pr["end"],
                                        "Hours":  pr.get("hours", "—"),
                                        "Status": pr.get("status", "—").upper(),
                                    } for pr in cur_sook["pranas"]]
                                    st.dataframe(prana_rows, use_container_width=True, hide_index=True)

    with tab_charts:
        st.subheader("Divisional Charts (Varga)")
        div_charts = chart_data.get("divisional_charts", {})
        if div_charts:
            selected = st.selectbox("Select Varga Chart", list(div_charts.keys()), index=0)
            rows = [
                {"Planet": str(k), "Sign": str(v.get("sign")), "Position": str(v.get("position"))}
                for k, v in div_charts[selected].items()
            ]
            st.dataframe(rows, use_container_width=True, hide_index=True)
        else:
            st.info("Divisional chart data not available.")

    with tab_ashtak:
        st.subheader("Ashtakavarga — House Strength Scores")
        scores = chart_data.get("ashtakavarga", {}).get("scores", {})
        if scores:
            ashtak_rows = []
            for h in range(1, 13):
                pts = scores.get(h, scores.get(str(h), 0))
                try:
                    pts = int(pts)
                    strength = "Strong" if pts >= 30 else ("Weak" if pts <= 22 else "Average")
                except (TypeError, ValueError):
                    strength = "—"
                ashtak_rows.append({"House": f"H{h}", "SAV Points": pts, "Strength": strength})
            st.dataframe(ashtak_rows, use_container_width=True, hide_index=True)
            st.caption("SAV: Sarvashtakavarga. Strong ≥ 30 | Average 23–29 | Weak ≤ 22 (max ~56)")
        else:
            st.info("Ashtakavarga data not available.")

    with tab_panchang:
        st.subheader("Panchang Details")
        panchang_d = chart_data.get("panchang", {})
        if panchang_d:
            elements = panchang_d.get("elements", [])
            events   = panchang_d.get("events", [])
            festivals = panchang_d.get("festivals", [])

            if elements:
                _KEY_ORDER = [
                    "Tithi", "Day (Var)", "Nakshatra", "Yoga", "Karana",
                    "Fortnight (Paksha)", "Amanta Month", "Season (Ritu)",
                    "Abhijit Muhurta", "Rahu Kala", "Gulikai Kala", "Yamaganda",
                    "Shak Samvat", "Vikram Samvat",
                ]
                seen_ck: set = set()
                panchang_rows = []
                for ck in _KEY_ORDER:
                    for e in elements:
                        if e.get("kalChakra") == ck and ck not in seen_ck:
                            seen_ck.add(ck)
                            panchang_rows.append({
                                "Element": ck,
                                "Value":   e.get("name", "—"),
                                "From":    (e.get("start") or "")[:16],
                                "To":      (e.get("end") or "")[:16],
                            })
                            break
                if panchang_rows:
                    st.dataframe(panchang_rows, use_container_width=True, hide_index=True)

            if events:
                st.markdown("**Celestial Events**")
                event_rows = [
                    {"Event": e.get("name", "?"), "Time": (e.get("time") or "")[:16]}
                    for e in events
                ]
                st.dataframe(event_rows, use_container_width=True, hide_index=True)

            if festivals:
                st.markdown("**Upcoming Festivals (next 30 days)**")
                fest_rows = [{
                    "Festival": f.get("name", "?"),
                    "Masa":     f.get("masa", ""),
                    "Tithi":    f.get("tithi", ""),
                    "From":     (f.get("start") or "")[:10],
                    "To":       (f.get("end") or "")[:10],
                } for f in festivals]
                st.dataframe(fest_rows, use_container_width=True, hide_index=True)
        else:
            st.info("Panchang data not available.")

    st.markdown("<br>", unsafe_allow_html=True)
    _, c2, _ = st.columns([1, 1.5, 1])
    with c2:
        if st.button("Proceed to Astrologer Consultation ✦", use_container_width=True):
            st.session_state.app_stage = "agent_selection"
            st.rerun()


def render_agent_selection() -> None:
    st.markdown(
        """
<div class="header-container" style="animation:fadeIn 0.5s ease both;">
  <div>
    <h1 class="luxury-title">🔮 ASTROLOGER DIRECTORY</h1>
    <div class="luxury-subtitle">Select a Dedicated Specialist</div>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )

    agents = st.session_state.astrologers or {}
    cols = st.columns(3)
    for i, (key, agent) in enumerate(agents.items()):
        with cols[i % 3]:
            agent_id = get_agent_id(agent)
            avatar = agent.get("avatar", "🧿")
            name = agent.get("name", agent_id)
            spec = agent.get("specialization", "Astrology")
            desc = agent.get("description", "")
            st.markdown(
                f"""
<div class="bloomberg-card" style="text-align:center;min-height:180px;">
  <div style="font-size:2.4rem;margin-bottom:0.4rem;">{avatar}</div>
  <div style="font-family:'Cinzel',serif;font-size:1.05rem;color:#0F172A;font-weight:600;">{name}</div>
  <div style="font-size:0.73rem;color:#B89C72;text-transform:uppercase;
              letter-spacing:0.06em;margin:0.2rem 0 0.5rem 0;">{spec}</div>
  <div style="font-size:0.8rem;color:#64748B;line-height:1.5;">{desc}</div>
</div>
""",
                unsafe_allow_html=True,
            )
            if st.button(f"Consult {name}", use_container_width=True, key=f"sel_{agent_id}"):
                st.session_state.consulting_agent = agent_id
                st.session_state.app_stage = "consultation"
                st.rerun()


def render_consultation() -> None:
    agent_id = st.session_state.consulting_agent
    agents = st.session_state.astrologers or {}
    if not agent_id or agent_id not in agents:
        st.session_state.app_stage = "agent_selection"
        st.rerun()

    info = agents[agent_id]
    display_name = info.get("name", get_agent_id(info))

    st.markdown(
        f"""
<div style="animation:fadeIn 0.4s ease both;">
<div class="header-container">
  <div>
    <h1 class="luxury-title" style="font-size:1.8rem;">💬 CONSULTATION HUB</h1>
    <div class="luxury-subtitle">Stateful AI Astro-Intelligence Interface</div>
  </div>
</div>
<div class="bloomberg-card" style="margin-bottom:1rem;display:flex;gap:1rem;align-items:center;">
  <div style="font-size:2.4rem;">{info.get('avatar', '🧿')}</div>
  <div>
    <div style="font-size:0.7rem;color:#B89C72;text-transform:uppercase;
                letter-spacing:0.06em;margin-bottom:0.15rem;">Active Consultant</div>
    <div style="font-family:'Cinzel',serif;color:#0F172A;font-size:1.05rem;
                font-weight:600;">{display_name}</div>
    <div style="font-size:0.8rem;color:#64748B;">{info.get('specialization', 'Astrology')}</div>
  </div>
</div>
</div>
""",
        unsafe_allow_html=True,
    )

    if st.button("← Back to Directory", use_container_width=False):
        st.session_state.consulting_agent = None
        st.session_state.messages = []
        st.session_state.app_stage = "agent_selection"
        st.rerun()

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_query = st.chat_input(f"Ask {info.get('name', 'your astrologer')}...")
    if not user_query:
        return

    st.session_state.messages.append({"role": "user", "content": user_query})
    with st.chat_message("user"):
        st.markdown(user_query)

    with st.chat_message("assistant"):
        # st.write_stream consumes the generator and renders each chunk
        # as it arrives — true word-by-word streaming.
        response_text = st.write_stream(
            BackendAPI.stream_chat_message(
                session_id=st.session_state.session_id,
                message=user_query,
                agent_id=agent_id,
            )
        )

    # write_stream returns the full concatenated string
    if not response_text:
        response_text = "No response received."

    st.session_state.messages.append({"role": "assistant", "content": response_text})


def main() -> None:
    healthy, health_error = backend_is_healthy()

    if not healthy:
        st.markdown(
            f"""
<div class="bloomberg-card" style="max-width:720px;margin:4rem auto;text-align:center;padding:2.5rem;">
  <div style="font-size:2.5rem;margin-bottom:0.8rem;">🚨</div>
  <div style="font-family:'Cinzel',serif;font-size:1.3rem;color:#B89C72;">Backend Unavailable</div>
  <div style="font-size:0.9rem;color:#64748B;margin-top:0.7rem;line-height:1.6;">
    Unable to reach <code>/api/v1/health</code>.<br>
    Please start the FastAPI backend and refresh.
  </div>
  <div style="font-size:0.78rem;color:#94A3B8;margin-top:1rem;">
    BASE_URL: <code>{BackendAPI.BASE_URL}</code>
    {"<br>Error: " + health_error if health_error else ""}
  </div>
</div>
""",
            unsafe_allow_html=True,
        )
        st.stop()

    init_state()

    if st.session_state.agents_error:
        st.error("Unable to fetch astrologers from backend. Please check /api/v1/agents.")
        st.stop()

    with st.sidebar:
        render_sidebar(healthy=healthy)
        st.markdown("---")
        with st.expander("🛠️ System Health", expanded=False):
            st.caption(f"**Backend:** `{BackendAPI.BASE_URL}`")
            st.markdown(f"**Status:** :{'green' if healthy else 'red'}[{'Online' if healthy else 'Offline'}]")
            st.caption(f"**Session:** `{st.session_state.session_id}`")
            st.caption(f"**Agents loaded:** {len(st.session_state.astrologers)}")
            if health_error:
                st.error(health_error)

    stage = st.session_state.app_stage
    dispatch = {
        "onboarding":      render_onboarding,
        "processing":      render_processing,
        "dashboard":       render_dashboard,
        "agent_selection": render_agent_selection,
        "consultation":    render_consultation,
    }
    if stage in dispatch:
        dispatch[stage]()
    else:
        st.session_state.app_stage = "onboarding"
        st.rerun()


if __name__ == "__main__":
    main()
