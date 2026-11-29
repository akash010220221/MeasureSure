from django.db import migrations, models


class Migration(migrations.Migration):
    """
    Add email_verified. Users that already exist are marked verified (default
    True while the column is added) so nobody is locked out; the default is then
    switched to False so every new registration must verify.
    """

    dependencies = [
        ("accounts", "0002_alter_user_managers"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="email_verified",
            field=models.BooleanField(default=True),
        ),
        migrations.AlterField(
            model_name="user",
            name="email_verified",
            field=models.BooleanField(default=False),
        ),
    ]
