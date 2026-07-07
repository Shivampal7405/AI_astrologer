"""
Thin FastAPI route layer with production-stable API contracts.
"""

from __future__ import annotations

import logging
import time
import uuid
from typing import Annotated, Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from app.agents.registry import AgentRegistry
from app.api.dependencies import get_agent_registry, get_memory_manager, get_orchestrator, get_tool_registry, verify_api_key
from app.api.responses import error_response, success_response
from app.core.orchestrator import Orchestrator
from app.memory import MemoryManager
from app.tools.registry import ToolRegistry
from app.schemas.chart import ChartSummary, GenerateChartRequest
from app.schemas.api.chat_request import ChatRequest
from app.schemas.request_context import RequestContext
from app.schemas.session_state import SessionState, OnboardingStage
from app.schemas.reasoning_trace import ReasoningTrace
from app.utils.geocode import geocode_place  # async via httpx
from app.middleware.request_tracing import get_request_id
from app.api.adapters.json_adapter import JSONResponseAdapter
from app.api.adapters.sse_adapter import SSEResponseAdapter
from app.schemas.api.agent_response import AgentsResponse

logger = logging.getLogger("kundali.routes")
# All protected routes share this dependency. No-op when API_KEY env var is empty.
router = APIRouter(dependencies=[Depends(verify_api_key)])

OrchestratorDep = Annotated[Orchestrator, Depends(get_orchestrator)]
MemoryDep = Annotated[MemoryManager, Depends(get_memory_manager)]


def _error_500(message: str, code: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=error_response(message=message, error_code=code),
    )


async def _resolve_lat_lon(lat: Optional[float], lon: Optional[float], place: Optional[str]) -> tuple[float, float]:
    if lat is not None and lon is not None:
        return float(lat), float(lon)
    if place:
        resolved = await geocode_place(place)
        if resolved:
            return float(resolved[0]), float(resolved[1])
    raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail=error_response(
            message="Latitude/longitude required when place cannot be geocoded.",
            error_code="VALIDATION_ERROR",
        ),
    )


def _extract_summary_from_context(session_id: str, ctx: Dict[str, Any]) -> Dict[str, Any]:
    birth_chart = ctx.get("birth_chart") or {}
    planets = birth_chart.get("planets") or []
    dashas = (ctx.get("dashas") or {}).get("vimshottari") or []

    moon_sign = "Unknown"
    lagna = "Unknown"
    sun_sign = "Unknown"
    nakshatra = "Unknown"

    for p in planets:
        p_name = (p.get("name") or p.get("planet") or "").lower()
        rashi_name = (
            (p.get("rashi") or {}).get("name")
            or p.get("sign_name")
            or p.get("sign")
            or "Unknown"
        )
        p_nak = (p.get("nakshtra") or {}).get("name") or (p.get("nakshatra") or {}).get("name")
        if "ascendant" in p_name or "lagna" in p_name:
            lagna = rashi_name
        elif "moon" in p_name:
            moon_sign = rashi_name
            if p_nak:
                nakshatra = p_nak
        elif "sun" in p_name:
            sun_sign = rashi_name

    current_dasha = "Unknown"
    if dashas:
        current_dasha = dashas[0].get("lord") or dashas[0].get("planet") or "Unknown"

    key_insights = [
        f"Moon sign: {moon_sign}",
        f"Lagna: {lagna}",
        f"Current dasha: {current_dasha}",
    ]

    summary_model = ChartSummary(
        session_id=session_id,
        moon_sign=moon_sign,
        lagna=lagna,
        sun_sign=sun_sign,
        current_dasha=current_dasha,
    )

    summary = summary_model.model_dump()
    summary["nakshatra"] = nakshatra
    summary["key_insights"] = key_insights
    return summary


@router.post("/generate-chart")
async def generate_chart(
    request: GenerateChartRequest,
    orchestrator: OrchestratorDep,
    memory: MemoryDep,
):
    start = time.perf_counter()
    chart_req = request.input_data

    lat, lon = await _resolve_lat_lon(chart_req.lat, chart_req.lon, chart_req.place)
    input_data = {
        "dob": chart_req.dob,
        "tob": chart_req.tob,
        "lat": lat,
        "lon": lon,
        "lang": chart_req.lang or "en",
    }

    ctx = await orchestrator.get_or_build_context(chart_req.session_id, input_data)
    if ctx is None:
        logger.error("generate-chart failed session=%s", chart_req.session_id)
        raise _error_500("Failed to build astrological chart.", "CHART_BUILD_FAILED")

    if hasattr(ctx, "model_dump"):
        ctx = ctx.model_dump()

    summary = _extract_summary_from_context(chart_req.session_id, ctx)

    # Persist SessionState so /chat skips onboarding — generate-chart already has all birth data
    state_dict = await memory.async_get_session_state(chart_req.session_id)
    session_state = SessionState(**state_dict) if state_dict else SessionState(session_id=chart_req.session_id)
    session_state.dob = chart_req.dob
    session_state.tob = chart_req.tob
    session_state.birth_place = chart_req.place
    session_state.lat = lat
    session_state.lon = lon
    if chart_req.name:
        session_state.user_name = chart_req.name
    session_state.onboarding_completed = True
    session_state.chart_generated = True
    session_state.current_stage = OnboardingStage.CONSULTATION
    await memory.async_set_session_state(chart_req.session_id, session_state)

    elapsed = round((time.perf_counter() - start) * 1000)
    logger.info("generate-chart session=%s completed_in=%dms", chart_req.session_id, elapsed)

    return success_response(
        data={
            "session_id": chart_req.session_id,
            "summary": summary,
            "chart_data": ctx,
        },
        message="Chart generated successfully.",
    )


@router.post("/chat")
async def chat(
    request: ChatRequest,
    orchestrator: OrchestratorDep,
    memory: MemoryDep,
):
    start = time.perf_counter()
    if request.agent_id:
        memory.set_agent(request.session_id, request.agent_id)

    req_id = get_request_id() or uuid.uuid4().hex
    trace = ReasoningTrace(request_id=req_id)
    req_ctx = RequestContext(
        request_id=req_id,
        session_id=request.session_id,
        user_input=request.message,
        agent_id=request.agent_id,
        trace=trace,
    )

    if request.stream:
        stream_gen = orchestrator.handle_request_stream(req_ctx)
        adapted_stream = SSEResponseAdapter.stream_response(stream_gen, request_id=req_id)
        return StreamingResponse(adapted_stream, media_type="text/event-stream")

    result = await orchestrator.handle_request(req_ctx)

    if result.get("status") == "error":
        logger.error("chat failed session=%s error=%s", request.session_id, result.get("response"))
        raise _error_500(result.get("response", "Internal execution error."), "CHAT_FAILED")

    if result.get("status") in ["missing_data", "onboarding", "chart_ready"]:
        status_val = result.get("status")
        msg_map = {
            "onboarding":  "Onboarding in progress.",
            "chart_ready": "Chart generated — ready for consultation.",
            "missing_data": "Birth details required.",
        }
        return success_response(
            data={
                "response": result.get("response"),
                "agent": None,
                "session_id": request.session_id,
                "insights": [],
                "status": status_val,
            },
            message=msg_map.get(status_val, "OK"),
        )

    elapsed = round((time.perf_counter() - start) * 1000)
    logger.info("chat session=%s completed_in=%dms", request.session_id, elapsed)

    adapted_response = JSONResponseAdapter.adapt(result, session_id=request.session_id)
    return adapted_response


@router.get("/health")
async def health_check():
    return success_response(
        data={"status": "healthy", "service": "kundali-intelligence", "version": "1.0.0"},
        message="System is operational."
    )

AgentRegistryDep = Annotated[AgentRegistry, Depends(get_agent_registry)]
ToolRegistryDep  = Annotated[ToolRegistry,  Depends(get_tool_registry)]


@router.get("/agents", response_model=AgentsResponse)
async def list_agents(agent_registry: AgentRegistryDep):
    try:
        from app.schemas.api.agent_response import AgentsResponse, AgentsResponseData, AgentMetadata

        metadata_list = [
            AgentMetadata(
                id=m.agent_id,
                name=m.name,
                specialization=m.primary_focus,
                description=m.description,
                avatar="🧿"
            )
            for m in agent_registry.list_metadata()
        ]

        return AgentsResponse(
            status="success",
            data=AgentsResponseData(agents=metadata_list, count=len(metadata_list)),
            message=f"{len(metadata_list)} agent(s) available."
        )
    except Exception as exc:
        logger.error("[Agents] Failed to list agents: %s", exc)
        raise _error_500(f"Agent registry error: {exc}", "AGENT_REGISTRY_ERROR")


@router.get("/agents/{agent_id}")
async def get_agent_detail(agent_id: str, agent_registry: AgentRegistryDep):
    try:
        if agent_id not in agent_registry.list_agents():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=error_response(
                    message=f"Agent '{agent_id}' not found.",
                    error_code="AGENT_NOT_FOUND",
                ),
            )
        for m in agent_registry.list_metadata():
            if m.agent_id == agent_id:
                return success_response(data=m.to_dict(), message=f"Agent '{agent_id}' found.")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error_response(
                message=f"Agent '{agent_id}' metadata not available.",
                error_code="AGENT_NOT_FOUND",
            ),
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("[Agents] Detail fetch failed for %s: %s", agent_id, exc)
        raise _error_500(str(exc), "AGENT_DETAIL_ERROR")


@router.get("/tools")
async def list_tools(tool_registry: ToolRegistryDep):
    try:
        metadata_list = [m.to_dict() for m in tool_registry.list_metadata()]
        return success_response(
            data={"tools": metadata_list, "count": len(metadata_list)},
            message=f"{len(metadata_list)} tool(s) available.",
        )
    except Exception as exc:
        logger.error("[Tools] Failed to list tools: %s", exc)
        raise _error_500(f"Tool registry error: {exc}", "TOOL_REGISTRY_ERROR")
