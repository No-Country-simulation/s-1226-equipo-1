import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0007_remove_user_accounts_user_role_valid_and_more"),
        ("structure", "0002_unit"),
    ]

    operations = [
        migrations.CreateModel(
            name="UnitResident",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "relationship_type",
                    models.CharField(
                        choices=[("owner", "Owner"), ("resident", "Resident")],
                        default="resident",
                        max_length=20,
                    ),
                ),
                ("is_primary", models.BooleanField(default=False)),
                ("is_active", models.BooleanField(default=True)),
                (
                    "unit",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="resident_relationships",
                        to="structure.unit",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="unit_relationships",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        fields=("user", "unit"),
                        name="structure_unitresident_unique",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            ("relationship_type__in", ["owner", "resident"])
                        ),
                        name="structure_unitresident_relationship_valid",
                    ),
                ],
            },
        ),
    ]
