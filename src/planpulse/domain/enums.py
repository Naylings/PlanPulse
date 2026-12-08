from enum import Enum

class UserRole(str, Enum):
    """Daftar role resmi pengguna PlanPulse."""
    itAdmin = "IT_ADMIN"
    projectManager = "PROJECT_MANAGER"
    divisionCoordinator = "DIVISION_COORDINATOR"
    pic = "PIC"
    documentation = "DOCUMENTATION"

class TaskStatus(str, Enum):
    """Daftar status tugas SOP yang diizinkan"""
    notStarted = "NOT_STARTED"
    inProgress = "IN_PROGRESS"
    completed = "COMPLETED"
    onHold = "ON_HOLD"

class TaskPriority(str, Enum):
    """Tingkat prioritas tugas SOP"""
    low = "LOW"
    medium = "MEDIUM"
    high = "HIGH"
    critical = "CRITICAL"

class IssueUrgency(str, Enum):
    """Tingkat urgensi pelaporan kendala"""
    low = "LOW"
    medium = "MEDIUM"
    high = "HIGH"
    critical = "CRITICAL"