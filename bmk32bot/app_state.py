"""
Application state module.

Tracks the health and status of the application components.
"""

from enum import Enum
from typing import Dict, Any
from datetime import datetime


class ComponentStatus(Enum):
    """Status of an application component."""

    OK = "OK"
    DEGRADED = "DEGRADED"
    ERROR = "ERROR"
    UNKNOWN = "UNKNOWN"


class AppState:
    """Centralized application state management."""

    # Component statuses
    db_status = ComponentStatus.UNKNOWN
    db_error: str = ""
    logging_status = ComponentStatus.OK
    logging_error: str = ""
    wekan_status = ComponentStatus.UNKNOWN
    wekan_error: str = ""
    sources_status: Dict[str, ComponentStatus] = {}
    sources_error: Dict[str, str] = {}
    sources_last_check: Dict[str, datetime] = {}

    # Timestamps
    db_last_check: datetime = None
    wekan_last_check: datetime = None
    app_start_time: datetime = None

    # Error recovery
    db_connection_attempts = 0
    db_max_retry_attempts = 5

    @classmethod
    def mark_db_ok(cls):
        """Mark database as healthy."""
        cls.db_status = ComponentStatus.OK
        cls.db_error = ""
        cls.db_last_check = datetime.now()

    @classmethod
    def mark_db_error(cls, error: str):
        """Mark database as unhealthy."""
        cls.db_status = ComponentStatus.ERROR
        cls.db_error = error
        cls.db_last_check = datetime.now()
        cls.db_connection_attempts += 1

    @classmethod
    def mark_db_validation_error(cls, error: str):
        """Mark a validation/data error (not a DB connection issue)."""
        # Don't mark DB as unavailable for validation errors
        logger = __import__('logging').getLogger(__name__)
        logger.warning(f"Data validation error (DB is OK): {error}")

    @classmethod
    def mark_wekan_ok(cls):
        """Mark Wekan connection as healthy."""
        cls.mark_source_ok("wekan")

    @classmethod
    def mark_wekan_error(cls, error: str):
        """Mark Wekan connection as unhealthy."""
        cls.mark_source_error("wekan", error)

    @classmethod
    def mark_source_ok(cls, source: str):
        """Mark source connection as healthy."""
        cls.sources_status[source] = ComponentStatus.OK
        cls.sources_error[source] = ""
        cls.sources_last_check[source] = datetime.now()
        if source == "wekan":
            cls.wekan_status = ComponentStatus.OK
            cls.wekan_error = ""
            cls.wekan_last_check = cls.sources_last_check[source]

    @classmethod
    def mark_source_error(cls, source: str, error: str):
        """Mark source connection as unhealthy."""
        cls.sources_status[source] = ComponentStatus.ERROR
        cls.sources_error[source] = error
        cls.sources_last_check[source] = datetime.now()
        if source == "wekan":
            cls.wekan_status = ComponentStatus.ERROR
            cls.wekan_error = error
            cls.wekan_last_check = cls.sources_last_check[source]

    @classmethod
    def mark_logging_error(cls, error: str):
        """Mark logging as degraded."""
        cls.logging_status = ComponentStatus.DEGRADED
        cls.logging_error = error

    @classmethod
    def get_status(cls) -> Dict[str, Any]:
        """Get current application status."""
        sources_payload = {}
        for name, status in cls.sources_status.items():
            sources_payload[name] = {
                "status": status.value,
                "error": cls.sources_error.get(name, ""),
                "last_check": cls.sources_last_check.get(name).isoformat()
                if cls.sources_last_check.get(name)
                else None,
            }
        return {
            "database": {
                "status": cls.db_status.value,
                "error": cls.db_error,
                "last_check": cls.db_last_check.isoformat() if cls.db_last_check else None,
                "retry_attempts": cls.db_connection_attempts
            },
            "wekan": {
                "status": cls.wekan_status.value,
                "error": cls.wekan_error,
                "last_check": cls.wekan_last_check.isoformat() if cls.wekan_last_check else None,
            },
            "sources": sources_payload,
            "logging": {
                "status": cls.logging_status.value,
                "error": cls.logging_error
            },
            "app_uptime": (datetime.now() - cls.app_start_time).total_seconds() if cls.app_start_time else 0
        }

    @classmethod
    def is_db_available(cls) -> bool:
        """Check if database is available."""
        return cls.db_status == ComponentStatus.OK

    @classmethod
    def reset_retry_counter(cls):
        """Reset database retry counter after successful connection."""
        cls.db_connection_attempts = 0

    @classmethod
    def force_db_ok(cls):
        """Manually reset DB status to OK (for recovery)."""
        cls.db_status = ComponentStatus.OK
        cls.db_error = ""
        cls.db_connection_attempts = 0
