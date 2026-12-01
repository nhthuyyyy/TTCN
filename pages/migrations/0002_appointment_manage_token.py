import uuid

from django.db import migrations, models


def populate_manage_tokens(apps, schema_editor):
    Appointment = apps.get_model("pages", "Appointment")
    database = schema_editor.connection.alias
    for appointment in (
        Appointment.objects.using(database)
        .filter(manage_token__isnull=True)
        .iterator()
    ):
        appointment.manage_token = uuid.uuid4()
        appointment.save(using=database, update_fields=["manage_token"])


class Migration(migrations.Migration):

    dependencies = [
        ("pages", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="appointment",
            name="manage_token",
            field=models.UUIDField(
                blank=True,
                db_column="ma_bi_mat_quan_ly",
                editable=False,
                null=True,
            ),
        ),
        migrations.RunPython(
            populate_manage_tokens,
            reverse_code=migrations.RunPython.noop,
        ),
        migrations.AlterField(
            model_name="appointment",
            name="manage_token",
            field=models.UUIDField(
                db_column="ma_bi_mat_quan_ly",
                default=uuid.uuid4,
                editable=False,
                unique=True,
            ),
        ),
    ]
