from django.db import migrations


def move_roles_to_groups(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    Group = apps.get_model("auth", "Group")
    database = schema_editor.connection.alias

    tenant_group, _ = Group.objects.using(database).get_or_create(name="Tenant")
    landlord_group, _ = Group.objects.using(database).get_or_create(name="Landlord")

    # Переносим существующие роли пользователей в группы до удаления поля role.
    for user in User.objects.using(database).all().iterator():
        if getattr(user, "role", "tenant") == "landlord":
            user.groups.add(landlord_group)
        else:
            user.groups.add(tenant_group)


def reverse_move_roles(apps, schema_editor):
    # При откате миграции группы остаются; удалённое поле role
    # автоматически восстанавливается со значением tenant.
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0001_initial"),
        ("auth", "0012_alter_user_first_name_max_length"),
    ]

    operations = [
        migrations.RunPython(move_roles_to_groups, reverse_move_roles),
        migrations.RemoveField(model_name="user", name="role"),
    ]
