from django.db import migrations, models
from django.db.models import F, Value
from django.db.models.functions import Replace, Trim


def update_branding(apps, schema_editor):
    def rows(model):
        return apps.get_model(model).objects.using(schema_editor.connection.alias)

    posts = rows("core.BlogPost").alias(byline=Trim("author"))
    posts.filter(byline__iexact="Roots Party Media").update(author="Ukweli Party Media")
    posts.filter(byline__iexact="Roots Party").update(author="Ukweli Party")
    settings = rows("core.SiteSettings")
    settings.filter(site_name__iexact="Roots Party").update(site_name="Ukweli Party")
    settings.filter(site_tagline__iexact="TINGIZA MTI!").update(site_tagline="NGUVU KWA MWANANCHI!")
    rows("core.CarouselImage").filter(title__iexact="Roots Party Movement").update(
        title="Ukweli Party Movement"
    )
    vendors = rows("commerce.Vendor")
    vendors.filter(name__iexact="Roots Official").update(name="Ukweli Official")
    if not vendors.filter(slug="ukweli-official").exists():
        vendors.filter(name="Ukweli Official", slug="roots-official").update(slug="ukweli-official")
    for field in ("color_class", "content"):
        rows("core.Tribe").filter(**{field + "__contains": "-roots-"}).update(
            **{field: Replace(F(field), Value("-roots-"), Value("-brand-"))}
        )


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0068_sitesettings_home_mission_banner"),
        ("commerce", "0005_alter_vendor_is_verified_and_more"),
        ("aspirants", "0010_party_context"),
    ]
    operations = [
        migrations.RunPython(update_branding, migrations.RunPython.noop),
        migrations.AlterField(
            "blogpost", "author", models.CharField(default="Ukweli Party Media", max_length=100)
        ),
        migrations.AlterField(
            "leader", "slug",
            models.SlugField(blank=True, unique=True, help_text="URL friendly name, e.g. alex-kamau"),
        ),
        migrations.AlterField(
            "constituency", "economic_focus",
            models.TextField(blank=True, help_text="Local economic priorities and Ukweli Party agenda"),
        ),
        migrations.AlterField(
            "tribe", "color_class",
            models.CharField(max_length=50, help_text="Tailwind class e.g. text-brand-green"),
        ),
    ]
