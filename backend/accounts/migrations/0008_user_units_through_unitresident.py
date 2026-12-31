from django.db import migrations, models


def copy_legacy_unit_assignments(apps, schema_editor):
    alias = schema_editor.connection.alias
    User = apps.get_model("accounts", "User")
    UnitResident = apps.get_model("structure", "UnitResident")
    legacy_through = User._meta.get_field("units").remote_field.through

    UnitResident.objects.using(alias).bulk_create(
        [
            UnitResident(
                user_id=assignment.user_id,
                unit_id=assignment.unit_id,
                relationship_type="resident",
                is_primary=False,
                is_active=True,
            )
            for assignment in legacy_through.objects.using(alias).all().iterator()
        ],
        ignore_conflicts=True,
    )


def restore_legacy_unit_assignments(apps, schema_editor):
    alias = schema_editor.connection.alias
    User = apps.get_model("accounts", "User")
    UnitResident = apps.get_model("structure", "UnitResident")
    legacy_through = User._meta.get_field("units").remote_field.through

    legacy_through.objects.using(alias).bulk_create(
        [
            legacy_through(user_id=relation.user_id, unit_id=relation.unit_id)
            for relation in UnitResident.objects.using(alias).all().iterator()
        ],
        ignore_conflicts=True,
    )


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0007_remove_user_accounts_user_role_valid_and_more"),
        ("structure", "0003_unitresident"),
    ]

    operations = [
        migrations.RunPython(
            copy_legacy_unit_assignments,
            restore_legacy_unit_assignments,
        ),
        migrations.RemoveField(
            model_name="user",
            name="units",
        ),
        migrations.AddField(
            model_name="user",
            name="units",
            field=models.ManyToManyField(
                blank=True,
                related_name="users",
                through="structure.UnitResident",
                through_fields=("user", "unit"),
                to="structure.unit",
            ),
        ),
    ]
