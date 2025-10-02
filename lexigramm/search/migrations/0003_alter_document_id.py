from django.db import migrations, models
import uuid


def gen_uuids(apps, schema_editor):
    Document = apps.get_model("search", "Document")
    for row in Document.objects.all():
        row.uuid = uuid.uuid4()
        row.save(update_fields=["uuid"])


class Migration(migrations.Migration):

    dependencies = [
        ('search', '0002_alter_document_keywords_alter_document_title_and_more'),
    ]

    operations = [
        # 1. Добавляем временное поле uuid
        migrations.AddField(
            model_name='document',
            name='uuid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, null=True),
        ),

        # 2. Заполняем uuid для старых записей
        migrations.RunPython(gen_uuids, migrations.RunPython.noop),

        # 3. Делаем uuid NOT NULL
        migrations.AlterField(
            model_name='document',
            name='uuid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True),
        ),

        # 4. SQL: переключаем PK
        migrations.RunSQL(
            sql="""
                ALTER TABLE search_document DROP CONSTRAINT search_document_pkey;
                ALTER TABLE search_document ADD PRIMARY KEY (uuid);
            """,
            reverse_sql="""
                ALTER TABLE search_document DROP CONSTRAINT search_document_pkey;
                ALTER TABLE search_document ADD PRIMARY KEY (id);
            """,
        ),

        # 5. Удаляем старый id
        migrations.RemoveField(
            model_name='document',
            name='id',
        ),

        # 6. Переименовываем uuid → id
        migrations.RenameField(
            model_name='document',
            old_name='uuid',
            new_name='id',
        ),
    ]
