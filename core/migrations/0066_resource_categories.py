from django.db import migrations, models


def categorize_existing_resources(apps, schema_editor):
    Resource = apps.get_model('core', 'Resource')
    database = schema_editor.connection.alias

    for resource in Resource.objects.using(database).all().iterator():
        title = (resource.title or '').casefold()
        file_name = (resource.file.name or '').casefold()
        searchable = f'{title} {file_name}'

        if any(term in searchable for term in ('financial', 'audit report', 'accounts')):
            category = 'financial'
        elif 'logo' in searchable or 'branding' in searchable:
            category = 'branding'
        elif any(term in searchable for term in ('aspirant', 'nomination fee', 'registration request')):
            category = 'aspirants'
        elif any(term in searchable for term in ('support the movement', 'join the ukweli party')):
            category = 'campaign'
        elif file_name.endswith('.pdf') or 'constitution' in searchable:
            category = 'party_docs'
        else:
            category = 'other'

        Resource.objects.using(database).filter(pk=resource.pk).update(category=category)


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0065_site_copy_overrides'),
    ]

    operations = [
        migrations.AddField(
            model_name='resource',
            name='category',
            field=models.CharField(
                choices=[
                    ('party_docs', 'Official Party Documents'),
                    ('financial', 'Financial Reports'),
                    ('aspirants', 'Aspirant Resources'),
                    ('campaign', 'Campaign & Support Materials'),
                    ('branding', 'Party Branding'),
                    ('other', 'Other Resources'),
                ],
                default='other',
                max_length=20,
            ),
        ),
        migrations.RunPython(categorize_existing_resources, migrations.RunPython.noop),
    ]
