from enum import StrEnum


class UserRole(StrEnum):
    """Authorization roles supported by the system."""

    OPERATOR = "OPERATOR"
    PLANNER = "PLANNER"
    ADMIN = "ADMIN"


class AccountStatus(StrEnum):
    """Administratively distinct user-account lifecycle states."""

    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    DEACTIVATED = "DEACTIVATED"


class VideoStatus(StrEnum):
    """Lifecycle states of an uploaded video's processing pipeline."""

    PENDING = "PENDING"
    EXTRACTING = "EXTRACTING"
    INFERENCE = "INFERENCE"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class SeverityLevel(StrEnum):
    """Human-readable hazard severity bands."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class TicketStatus(StrEnum):
    """Workflow states of a support ticket."""

    OPEN = "OPEN"
    IN_REVIEW = "IN_REVIEW"
    RESOLVED = "RESOLVED"


class MapStyle(StrEnum):
    """Map tile styles available to a user."""

    SATELLITE = "SATELLITE"
    TOPOGRAPHIC = "TOPOGRAPHIC"
