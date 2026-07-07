"""
Evaluation Framework — Kundali Intelligence Quality Monitor
============================================================

Tracks system quality across all production dimensions:
  - Reasoning consistency
  - Planner correctness
  - Tool accuracy
  - Response latency
  - Confidence calibration
  - Hallucination incidents (triggered by human flag or heuristic)

Design rules:
  - Every metric stored in a structured JSON log file
  - No LLM calls — deterministic scoring wherever possible
  - Callable after every agent turn (non-blocking try/except)
  - Queryable for dashboards and aggregates
"""

import json
import os
import time
import logging
from typing import Any, Dict, List, Optional
from datetime import datetime, timezone
from pydantic import BaseModel, Field

logger = logging.getLogger("kundali.evaluation")

_EVAL_DIR = os.path.join(
    os.path.dirname(__file__), "..", "..", "data", "evaluation_logs"
)


# Metric schemas

class EvalEntry(BaseModel):
    """One recorded evaluation event."""

    # Identity
    event_id: str = Field(default_factory=lambda: f"eval_{int(time.time() * 1000)}")
    request_id: str = ""
    session_id: str = ""
    agent_id: str = ""
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    # Planner quality
    planner_action: Optional[str] = None        # answer / use_tool / ask_clarification
    planner_tool: Optional[str] = None
    planner_intent: Optional[str] = None
    planner_correct: Optional[bool] = None      # Human-tagged or heuristic

    # Reasoner quality
    confidence_level: Optional[str] = None      # high / medium / low / mixed
    num_insights: int = 0
    num_conflicts: int = 0
    num_contradictions: int = 0
    reasoning_consistent: Optional[bool] = None # Set by consistency checker

    # Tool accuracy
    tool_called: Optional[str] = None
    tool_status: Optional[str] = None           # success / error / skipped
    tool_latency_ms: Optional[float] = None

    # Response quality
    response_latency_ms: Optional[float] = None
    response_length_chars: int = 0

    # Safety
    hallucination_flagged: bool = False
    hallucination_note: Optional[str] = None

    # Aggregate score (0.0 – 1.0, computed at log time)
    quality_score: Optional[float] = None


# Scoring helpers

def _compute_quality_score(entry: EvalEntry) -> float:
    """
    Deterministic 0.0–1.0 quality score based on measurable signals.

    Rubric:
      Planner correct         → +0.25
      Reasoning consistent    → +0.25
      Tool succeeded          → +0.20
      Latency < 5s            → +0.15
      No hallucination        → +0.15
    """
    score = 0.0

    if entry.planner_correct is True:
        score += 0.25
    elif entry.planner_correct is None:
        score += 0.125  # unknown = half credit

    if entry.reasoning_consistent is True:
        score += 0.25
    elif entry.reasoning_consistent is None:
        score += 0.125

    if entry.tool_status == "success":
        score += 0.20
    elif entry.tool_status in (None, "skipped"):
        score += 0.20  # no tool = not penalised

    if entry.response_latency_ms is not None and entry.response_latency_ms < 5000:
        score += 0.15
    elif entry.response_latency_ms is None:
        score += 0.075

    if not entry.hallucination_flagged:
        score += 0.15

    return round(min(score, 1.0), 3)


def _is_reasoning_consistent(entry: EvalEntry) -> bool:
    """
    Heuristic consistency check.
    Flags inconsistency if confidence is 'high' but many conflicts exist,
    or if confidence is 'low' but zero conflicts (overcautious).
    """
    conf = entry.confidence_level
    n_conflicts = entry.num_conflicts

    if conf == "high" and n_conflicts >= 3:
        return False   # Overconfident
    if conf == "low" and n_conflicts == 0 and entry.num_insights >= 3:
        return False   # Overcautious / calibration bug
    return True


# EvaluationLogger

class EvaluationLogger:
    """
    Records, scores, and persists evaluation events.
    One JSON Lines file per day in data/evaluation_logs/.

    Usage in AgentExecutor (or anywhere post-response):
        EvaluationLogger().record(entry)
    """

    def __init__(self, log_dir: str = _EVAL_DIR):
        self._log_dir = os.path.abspath(log_dir)
        os.makedirs(self._log_dir, exist_ok=True)

    # Public API

    def record(self, entry: EvalEntry) -> EvalEntry:
        """
        Score the entry, write it to the daily log, and return the scored entry.
        Non-blocking: any write errors are logged, not raised.
        """
        # Heuristic consistency check
        if entry.reasoning_consistent is None:
            entry.reasoning_consistent = _is_reasoning_consistent(entry)

        # Compute quality score
        entry.quality_score = _compute_quality_score(entry)

        self._write(entry)

        logger.info(
            f"[Eval] request={entry.request_id} agent={entry.agent_id} "
            f"score={entry.quality_score} confidence={entry.confidence_level} "
            f"latency={entry.response_latency_ms}ms "
            f"hallucination={entry.hallucination_flagged}"
        )

        return entry

    def get_daily_summary(self, date_str: Optional[str] = None) -> Dict[str, Any]:
        """Return daily aggregate metrics (date, requests, score, latency, distributions)."""
        date_str = date_str or datetime.now().strftime("%Y-%m-%d")
        entries = self._read_day(date_str)

        if not entries:
            return {"date": date_str, "total_requests": 0}

        total = len(entries)
        return {
            "date": date_str,
            "total_requests": total,
            "avg_quality_score": round(
                sum(e.get("quality_score", 0) or 0 for e in entries) / total, 3
            ),
            "avg_latency_ms": round(
                sum(e.get("response_latency_ms", 0) or 0 for e in entries) / total, 1
            ),
            "hallucination_rate": round(
                sum(1 for e in entries if e.get("hallucination_flagged")) / total, 4
            ),
            "confidence_distribution": self._count_field(entries, "confidence_level"),
            "planner_action_distribution": self._count_field(entries, "planner_action"),
            "tool_success_rate": self._tool_success_rate(entries),
            "consistency_rate": round(
                sum(1 for e in entries if e.get("reasoning_consistent")) / total, 3
            ),
            "avg_insights": round(
                sum(e.get("num_insights", 0) for e in entries) / total, 1
            ),
            "avg_conflicts": round(
                sum(e.get("num_conflicts", 0) for e in entries) / total, 1
            ),
        }

    def flag_hallucination(self, request_id: str, note: str) -> None:
        """
        Retroactively flag a recorded entry as containing a hallucination.
        Used by human reviewers or automated checks.
        """
        # Rewrite today's log with the flag applied
        date_str = datetime.now().strftime("%Y-%m-%d")
        entries = self._read_day(date_str)
        updated = False
        for entry in entries:
            if entry.get("request_id") == request_id:
                entry["hallucination_flagged"] = True
                entry["hallucination_note"] = note
                # Rescore
                e = EvalEntry(**entry)
                e.quality_score = _compute_quality_score(e)
                entry["quality_score"] = e.quality_score
                updated = True

        if updated:
            self._rewrite_day(date_str, entries)
            logger.warning(f"[Eval] Hallucination flagged: request_id={request_id} note={note}")

    # Private helpers

    def _log_path(self, date_str: str) -> str:
        return os.path.join(self._log_dir, f"eval_{date_str}.jsonl")

    def _write(self, entry: EvalEntry) -> None:
        try:
            path = self._log_path(datetime.now().strftime("%Y-%m-%d"))
            with open(path, "a", encoding="utf-8") as f:
                f.write(entry.model_dump_json() + "\n")
        except Exception as e:
            logger.error(f"[Eval] Failed to write eval entry: {e}")

    def _read_day(self, date_str: str) -> List[Dict[str, Any]]:
        path = self._log_path(date_str)
        if not os.path.exists(path):
            return []
        entries = []
        try:
            with open(path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        entries.append(json.loads(line))
        except Exception as e:
            logger.error(f"[Eval] Failed to read eval log for {date_str}: {e}")
        return entries

    def _rewrite_day(self, date_str: str, entries: List[Dict[str, Any]]) -> None:
        path = self._log_path(date_str)
        try:
            with open(path, "w", encoding="utf-8") as f:
                for e in entries:
                    f.write(json.dumps(e) + "\n")
        except Exception as e:
            logger.error(f"[Eval] Failed to rewrite eval log: {e}")

    @staticmethod
    def _count_field(entries: List[Dict], field: str) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for e in entries:
            val = str(e.get(field) or "unknown")
            counts[val] = counts.get(val, 0) + 1
        return counts

    @staticmethod
    def _tool_success_rate(entries: List[Dict]) -> float:
        tool_entries = [e for e in entries if e.get("tool_called")]
        if not tool_entries:
            return 1.0
        successes = sum(1 for e in tool_entries if e.get("tool_status") == "success")
        return round(successes / len(tool_entries), 3)
