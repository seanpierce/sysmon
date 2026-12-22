"""Public SysMon API."""

from .metrics import get_metrics, get_top_processes

__all__ = ["get_metrics", "get_top_processes"]
