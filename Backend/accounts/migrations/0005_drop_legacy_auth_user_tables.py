"""
Drop the unused auth_user / auth_user_groups / auth_user_user_permissions
tables left behind when the project switched to the custom accounts.User
model after Django's auth migrations had already run.

Safety: PostgreSQL only, only if all three tables exist and are empty,
and only if no other table still has a foreign key into auth_user.
Anything unexpected → the tables are left untouched.
"""

from django.db import migrations

LEGACY = ["auth_user_user_permissions", "auth_user_groups", "auth_user"]


def drop_legacy_tables(apps, schema_editor):
    connection = schema_editor.connection
    if connection.vendor != "postgresql":
        return
    if apps.get_model("accounts", "User")._meta.db_table == "auth_user":
        return  # never drop the live user table
    qn = schema_editor.quote_name

    with connection.cursor() as cursor:
        for table in LEGACY:
            cursor.execute("SELECT to_regclass(%s)", [table])
            if cursor.fetchone()[0] is None:
                return  # already gone (or never existed)
            cursor.execute(f"SELECT EXISTS (SELECT 1 FROM {qn(table)})")
            if cursor.fetchone()[0]:
                return  # has data: leave everything alone

        # Any foreign key from a non-legacy table into auth_user means it's still referenced
        cursor.execute("""
            SELECT count(*) FROM information_schema.table_constraints tc
            JOIN information_schema.constraint_column_usage ccu
              ON tc.constraint_name = ccu.constraint_name AND tc.table_schema = ccu.table_schema
            WHERE tc.constraint_type = 'FOREIGN KEY' AND ccu.table_name = 'auth_user'
              AND tc.table_name <> ALL(%s)
        """, [LEGACY])
        if cursor.fetchone()[0]:
            return

        for table in LEGACY:  # children first
            cursor.execute(f"DROP TABLE {qn(table)}")


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0004_repoint_admin_log_user_fk"),
    ]

    operations = [
        migrations.RunPython(drop_legacy_tables, migrations.RunPython.noop),
    ]
