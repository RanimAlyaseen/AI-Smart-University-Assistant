"""M10 public interface: W1 (affected saved plans) and M11 (next sessions)."""

from __future__ import annotations

from app.modules.planner.service import affected_saved_plan_ids, next_sessions

__all__ = ["affected_saved_plan_ids", "next_sessions"]
