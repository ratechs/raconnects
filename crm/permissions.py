"""Lightweight role-based access (replaces Suite DJACL roles / security groups).

admin / manager : full access
user            : see everything; edit records they own (assigned to / created by) or unassigned ones
readonly        : view only
"""


def role_of(user):
    if not getattr(user, "is_authenticated", False):
        return "readonly"
    cached = getattr(user, "_crm_role", None)
    if cached:
        return cached
    if user.is_superuser:
        role = "admin"
    else:
        from .models import Profile
        profile = Profile.objects.filter(user=user).first()
        role = profile.role if profile else "user"
    user._crm_role = role
    return role


def can_create(user):
    return role_of(user) != "readonly"


def _owns(user, obj):
    owners = {getattr(obj, "assigned_to_id", None), getattr(obj, "created_by_id", None)}
    return user.pk in owners


def can_edit(user, obj):
    role = role_of(user)
    if role in ("admin", "manager"):
        return True
    if role == "readonly":
        return False
    return _owns(user, obj) or getattr(obj, "assigned_to_id", None) is None


def can_delete(user, obj):
    role = role_of(user)
    if role in ("admin", "manager"):
        return True
    if role == "readonly":
        return False
    return getattr(obj, "created_by_id", None) == user.pk


def get_module_queryset(request, module):
    queryset = module.model.objects.all()

    if module.key == "leads":
        role = role_of(request.user)

        # Admin and Manager can see every lead
        if role not in ("admin", "manager"):
            queryset = queryset.filter(
                assigned_to=request.user
            )

    return queryset
