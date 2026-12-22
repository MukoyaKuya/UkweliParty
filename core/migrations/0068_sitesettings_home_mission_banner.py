from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0067_rename_other_resource_category"),
    ]

    operations = [
        migrations.AddField(
            model_name="sitesettings",
            name="home_mission_banner",
            field=models.ImageField(
                blank=True,
                help_text="Optional background image for the homepage second scroll banner.",
                null=True,
                upload_to="site/home/",
            ),
        ),
    ]
