from django.db import migrations, models
import users.storage


class Migration(migrations.Migration):
    dependencies = [('users', '0008_member_membership_card')]

    operations = [
        migrations.AlterField(
            model_name='member',
            name='membership_card',
            field=models.FileField(
                blank=True,
                null=True,
                storage=users.storage.private_member_card_storage,
                upload_to='member_cards/',
            ),
        ),
    ]
