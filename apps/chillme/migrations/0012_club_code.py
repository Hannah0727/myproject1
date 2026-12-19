import secrets
import string

from django.db import migrations, models


def populate_codes(apps, schema_editor):
    Club = apps.get_model("chillme", "Club")
    alphabet = string.ascii_uppercase + string.digits
    used = set()
    for club in Club.objects.all().iterator():
        code = "".join(secrets.choice(alphabet) for _ in range(6))
        while code in used:
            code = "".join(secrets.choice(alphabet) for _ in range(6))
        used.add(code)
        club.code = code
        club.save(update_fields=["code"])


class Migration(migrations.Migration):
    dependencies = [("chillme", "0011_club_event_club_clubmessage_clubphoto_clubpost_and_more")]

    operations = [
        migrations.AddField(
            model_name="club",
            name="code",
            field=models.CharField(blank=True, max_length=6, null=True, verbose_name="俱樂部代碼"),
        ),
        migrations.RunPython(populate_codes, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="club",
            name="code",
            field=models.CharField(max_length=6, unique=True, verbose_name="俱樂部代碼"),
        ),
    ]
