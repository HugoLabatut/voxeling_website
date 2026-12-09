# Database cache table (CACHES in settings.py), shared by all workers

from django.core.management import call_command
from django.db import migrations

def create_cache_table(apps, schema_editor):
    call_command("createcachetable", database=schema_editor.connection.alias, verbosity=0)

class Migration(migrations.Migration):

    dependencies = [
        ("voxeling_main", "0011_page_custom_code"),
    ]

    operations = [
        migrations.RunPython(create_cache_table, migrations.RunPython.noop),
    ]
