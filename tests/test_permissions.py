import unittest
from planpulse.domain.enums import UserRole
from planpulse.domain.exceptions import PermissionDenied
from planpulse.domain.permissions import (
    PermissionAction,
    hasPermission,
    requirePermission,
)


class TestRolePermissions(unittest.TestCase):
    """Unit test untuk kebijakan hak akses berbasis role (PP-022)."""

    def testItAdminPermissions(self) -> None:
        """IT Admin boleh kelola user, tetapi ditolak mengubah status tugas."""
        self.assertTrue(hasPermission(UserRole.itAdmin, PermissionAction.manageUsers))
        with self.assertRaises(PermissionDenied):
            requirePermission(UserRole.itAdmin, PermissionAction.updateTaskStatus)

    def testProjectManagerPermissions(self) -> None:
        """Project Manager boleh kelola event & eskalasi, tetapi ditolak kelola user."""
        self.assertTrue(hasPermission(UserRole.projectManager, PermissionAction.manageEvents))
        self.assertTrue(hasPermission(UserRole.projectManager, PermissionAction.escalateIssue))
        with self.assertRaises(PermissionDenied):
            requirePermission(UserRole.projectManager, PermissionAction.manageUsers)

    def testDivisionCoordinatorPermissions(self) -> None:
        """Koordinator Divisi boleh kelola tugas divisinya, tetapi ditolak kelola event."""
        self.assertTrue(hasPermission(UserRole.divisionCoordinator, PermissionAction.manageTasks))
        with self.assertRaises(PermissionDenied):
            requirePermission(UserRole.divisionCoordinator, PermissionAction.manageEvents)

    def testPicPermissions(self) -> None:
        """PIC hanya boleh melihat tugas, update status, dan lapor kendala."""
        self.assertTrue(hasPermission(UserRole.pic, PermissionAction.viewTasks))
        self.assertTrue(hasPermission(UserRole.pic, PermissionAction.updateTaskStatus))
        self.assertTrue(hasPermission(UserRole.pic, PermissionAction.reportIssue))
        with self.assertRaises(PermissionDenied):
            requirePermission(UserRole.pic, PermissionAction.manageTasks)
        with self.assertRaises(PermissionDenied):
            requirePermission(UserRole.pic, PermissionAction.exportReports)

    def testDocumentationReadOnlyPermissions(self) -> None:
        """Dokumentasi hanya memiliki akses baca dan ekspor laporan."""
        self.assertTrue(hasPermission(UserRole.documentation, PermissionAction.viewTasks))
        self.assertTrue(hasPermission(UserRole.documentation, PermissionAction.viewAuditTrail))
        self.assertTrue(hasPermission(UserRole.documentation, PermissionAction.exportReports))
        with self.assertRaises(PermissionDenied):
            requirePermission(UserRole.documentation, PermissionAction.updateTaskStatus)
        with self.assertRaises(PermissionDenied):
            requirePermission(UserRole.documentation, PermissionAction.reportIssue)

    def testStringRoleAndInvalidRole(self) -> None:
        """String role valid dari database diterima; role asing melempar PermissionDenied."""
        self.assertTrue(hasPermission("PIC", PermissionAction.viewTasks))
        with self.assertRaises(PermissionDenied):
            requirePermission("GUEST", PermissionAction.viewTasks)


if __name__ == "__main__":
    unittest.main()