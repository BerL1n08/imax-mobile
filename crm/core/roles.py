"""Xodim rollari: har bir guruh qaysi bo'limlarda nima qila olishi."""
from django.contrib.auth.models import Group, Permission

ALL = ("view", "add", "change", "delete")

ROLES = {
    "Admin": {
        "category": ALL, "product": ALL, "customer": ALL,
        "order": ALL, "orderitem": ALL, "lead": ALL,
    },
    "Sotuvchi": {
        "category": ("view",), "product": ("view",),
        "customer": ("view", "add", "change"),
        "order": ("view", "add", "change"), "orderitem": ("view", "add", "change", "delete"),
        "lead": ("view", "change"),
    },
    "Omborchi": {
        "category": ALL, "product": ("view", "add", "change"),
        "order": ("view",), "orderitem": ("view",),
    },
}


def setup_roles():
    for group_name, models in ROLES.items():
        group, _ = Group.objects.get_or_create(name=group_name)
        codenames = [f"{action}_{model}" for model, actions in models.items() for action in actions]
        perms = Permission.objects.filter(content_type__app_label="core", codename__in=codenames)
        group.permissions.set(perms)
    return list(ROLES)
