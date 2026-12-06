from enum import Enum
from planpulse.domain.enums import UserRole
from planpulse.domain.exceptions import PermissionDenied

class PermissionAction(str, Enum):
    """Daftar aksi yang dikontrol oleh matriks hak akses (Bab 4 README)."""
    manageUsers = "MANAGE_USERS"
    manageEvents = "MANAGE_EVENTS"
    manageDivisions = "MANAGE_DIVISIONS"
    manageTasks = "MANAGE_TASKS"
    viewTasks = "VIEW_TASKS"
    updateTaskStatus = "UPDATE_TASK_STATUS"
    reportIssue = "REPORT_ISSUE"
    escalateIssue = "ESCALATE_ISSUE"
    viewAuditTrail = "VIEW_AUDIT_TRAIL"
    exportReports = "EXPORT_REPORTS"

rolePermissions: dict[UserRole, set[PermissionAction]] = {
    UserRole.itAdmin: {
        PermissionAction.manageUsers,
        PermissionAction.manageEvents,
        PermissionAction.manageDivisions,
        PermissionAction.manageTasks,
        PermissionAction.viewTasks,
        PermissionAction.viewAuditTrail,
        PermissionAction.exportReports,
    },
    UserRole.projectManager: {
        PermissionAction.manageEvents,
        PermissionAction.manageDivisions,
        PermissionAction.manageTasks,
        PermissionAction.viewTasks,
        PermissionAction.updateTaskStatus,
        PermissionAction.reportIssue,
        PermissionAction.escalateIssue,
        PermissionAction.viewAuditTrail,
        PermissionAction.exportReports,
    },
    UserRole.divisionCoordinator: {
        PermissionAction.manageDivisions,
        PermissionAction.manageTasks,
        PermissionAction.viewTasks,
        PermissionAction.updateTaskStatus,
        PermissionAction.reportIssue,
        PermissionAction.escalateIssue,
        PermissionAction.viewAuditTrail,
        PermissionAction.exportReports,
    },
    UserRole.pic: {
        PermissionAction.viewTasks,
        PermissionAction.updateTaskStatus,
        PermissionAction.reportIssue,
        PermissionAction.viewAuditTrail,
    },
    UserRole.documentation: {
        PermissionAction.viewTasks,
        PermissionAction.viewAuditTrail,
        PermissionAction.exportReports,
    },
}


def normalizeRole(role: UserRole | str) -> UserRole:
    """Mengonversi string role (misalnya dari database) menjadi enum UserRole."""
    if isinstance(role, UserRole):
        return role
    try:
        return UserRole(role)
    except ValueError as error:
        raise PermissionDenied(f"Role tidak dikenal: {role}") from error


def hasPermission(role: UserRole | str, action: PermissionAction) -> bool:
    """Mengembalikan True jika role memiliki izin untuk melakukan aksi tertentu."""
    normalizedRole = normalizeRole(role)
    allowedActions = rolePermissions.get(normalizedRole, set())
    return action in allowedActions


def requirePermission(role: UserRole | str, action: PermissionAction) -> None:
    """Memastikan role memiliki izin; melempar PermissionDenied jika ditolak."""
    if not hasPermission(role, action):
        normalizedRole = normalizeRole(role)
        raise PermissionDenied(
            f"Role '{normalizedRole.value}' tidak memiliki izin untuk '{action.value}'."
        )