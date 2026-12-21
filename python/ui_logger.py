"""Structured event logging: file (DEBUG) and stdout (INFO) streams."""
from __future__ import annotations
import logging as _logging


def _setup() -> _logging.Logger:
    """Initialize logger with file and console handlers"""
    log = _logging.getLogger("tactics.input")
    log.setLevel(_logging.DEBUG)
    if log.handlers:
        return log
    
    fmt = _logging.Formatter("%(asctime)s.%(msecs)03d  %(levelname)-5s  %(message)s", "%H:%M:%S")
    
    # File handler (DEBUG level)
    fh = _logging.FileHandler("tactics_input.log", "a", "utf-8")
    fh.setLevel(_logging.DEBUG)
    fh.setFormatter(fmt)
    log.addHandler(fh)
    
    # Console handler (INFO level)
    ch = _logging.StreamHandler()
    ch.setLevel(_logging.INFO)
    ch.setFormatter(fmt)
    log.addHandler(ch)
    
    return log


ILOG = _setup()


def _ilog(event: str, detail: str = "", level: int = _logging.DEBUG, 
          phase: object = None, caller: str = "") -> None:
    """
    Log an event with context.
    
    Args:
        event: Event name (e.g., "unit_selected")
        detail: Event details (optional)
        level: Logging level (DEBUG, INFO, WARNING)
        phase: Current game phase (optional)
        caller: Function name for context (optional)
    """
    phase_str = f"[{phase.name}]" if phase else "[UNKNOWN]"
    caller_str = f"  ← {caller}" if caller else ""
    msg = f"{phase_str:<18} {event:<22} {detail}{caller_str}"
    ILOG.log(level, msg)
