class PlanPulseError(Exception):
    """Base exception for PlanPulse."""

class ValidationError(PlanPulseError):
    """Raised when input validation fails."""

class PermissionDenied(PlanPulseError):
    """Raised when user has insufficient permission."""

class NotFound(PlanPulseError):
    """Raised when requested data does not exist."""


class DatabaseUnavailable(PlanPulseError):
    """Raised when database cannot be accessed."""