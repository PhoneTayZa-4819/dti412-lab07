from rest_framework import permissions


class IsStudentOrReadOnly(permissions.BasePermission):
    """
    Challenge C:
    - Requires authentication for all access (unauthenticated -> 401).
    - Grants read-only access (GET, HEAD, OPTIONS) to any authenticated user.
    - Permits students to create and edit/delete ONLY their own requests.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        if request.method in permissions.SAFE_METHODS:
            return True

        # Staff accounts without a StudentProfile remain read-only observers
        if request.user.is_staff and not hasattr(request.user, 'student_profile'):
            return False

        return True

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True

        return obj.student.user == request.user