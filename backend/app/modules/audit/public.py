"""M12 public interface (used by M1 and M5)."""

from __future__ import annotations

from app.modules.audit.service import purge_old_events, record_event, record_event_autonomous

__all__ = ["purge_old_events", "record_event", "record_event_autonomous"]
