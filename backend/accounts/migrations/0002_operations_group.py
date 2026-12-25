"""Create an "Operations" group with the permissions the Setu team needs.

Add a team member in the admin, tick "Staff status", and put them in this
group: they can search families and approve profiles, but cannot delete data
or manage other admin users.
"""
from django.db import migrations

PERMS = [
    ("account", ["view"]),
    ("student", ["view", "change"]),
    ("roleprofile", ["view", "change"]),
    ("draft", ["view"]),
]


def create_group(apps, schema_editor):
    from django.contrib.auth.management import create_permissions

    for app_config in apps.get_app_configs():
        app_config.models_module = True
        create_permissions(app_config, verbosity=0)
        app_config.models_module = None
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    group, _ = Group.objects.get_or_create(name="Operations")
    for model, actions in PERMS:
        for action in actions:
            perm = Permission.objects.filter(content_type__app_label="accounts", codename=f"{action}_{model}").first()
            if perm:
                group.permissions.add(perm)


def remove_group(apps, schema_editor):
    apps.get_model("auth", "Group").objects.filter(name="Operations").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0001_initial"),
        ("auth", "0012_alter_user_first_name_max_length"),
        ("contenttypes", "0002_remove_content_type_name"),
    ]
    operations = [migrations.RunPython(create_group, remove_group)]
