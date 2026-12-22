from django.db import migrations


def retire_old_mandates(apps, schema_editor):
    roles = apps.get_model("aspirants", "LeadershipRole").objects.using(schema_editor.connection.alias)
    # A fresh installation replays core.0027. Do not attribute its policies to another party.
    roles.filter(party_context__istartswith="A Roots Party ").update(party_context="")


class Migration(migrations.Migration):
    dependencies = [("aspirants", "0009_update_nomination_positions")]
    operations = [
        migrations.RenameField("leadershiprole", "roots_context", "party_context"),
        migrations.RunPython(retire_old_mandates, migrations.RunPython.noop),
    ]
