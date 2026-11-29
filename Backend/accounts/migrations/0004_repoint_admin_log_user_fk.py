"""
Repair databases where django_admin_log.user_id still references the old
auth_user table.

That happens when the admin app's migrations ran before AUTH_USER_MODEL was
switched to accounts.User: every save in the Django admin then fails with
"violates foreign key constraint django_admin_log_user_id_..._fk_auth_user_id".
This repoints the foreign key at the real user table. On a database created
from scratch the FK is already correct and nothing happens.
"""

from django.db import migrations

FIND_BAD_FKS = """
    SELECT tc.constraint_name
    FROM information_schema.table_constraints tc
    JOIN information_schema.key_column_usage kcu
      ON tc.constraint_name = kcu.constraint_name AND tc.table_schema = kcu.table_schema
    JOIN information_schema.constraint_column_usage ccu
      ON tc.constraint_name = ccu.constraint_name AND tc.table_schema = ccu.table_schema
    WHERE tc.constraint_type = 'FOREIGN KEY'
      AND tc.table_name = 'django_admin_log'
      AND kcu.column_name = 'user_id'
      AND ccu.table_name <> %s
"""


def repoint_admin_log_fk(apps, schema_editor):
    connection = schema_editor.connection
    if connection.vendor != "postgresql":
        return
    user_table = apps.get_model("accounts", "User")._meta.db_table
    qn = schema_editor.quote_name

    with connection.cursor() as cursor:
        cursor.execute("SELECT to_regclass('django_admin_log')")
        if cursor.fetchone()[0] is None:
            return  # admin app not migrated yet
        cursor.execute(FIND_BAD_FKS, [user_table])
        bad = [row[0] for row in cursor.fetchall()]
        if not bad:
            return

        for name in bad:
            cursor.execute(f"ALTER TABLE django_admin_log DROP CONSTRAINT {qn(name)}")
        # Rows pointing at users that don't exist in the real table would block the new FK
        cursor.execute(
            f"DELETE FROM django_admin_log WHERE user_id NOT IN (SELECT id FROM {qn(user_table)})"
        )
        cursor.execute(
            f"ALTER TABLE django_admin_log ADD CONSTRAINT "
            f"{qn('django_admin_log_user_id_fk_' + user_table)} "
            f"FOREIGN KEY (user_id) REFERENCES {qn(user_table)} (id) DEFERRABLE INITIALLY DEFERRED"
        )


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0003_user_email_verified"),
        ("admin", "0003_logentry_add_action_flag_choices"),
    ]

    operations = [
        migrations.RunPython(repoint_admin_log_fk, migrations.RunPython.noop),
    ]
