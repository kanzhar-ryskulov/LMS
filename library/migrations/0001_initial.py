# Generated for BookTrack MVP.

import django.db.models.deletion
from django.db import migrations, models


def create_default_categories(apps, schema_editor):
    Category = apps.get_model("library", "Category")
    defaults = [
        (1, "Литература / Художественная"),
        (2, "Религиозная"),
        (3, "Научная / Учебники"),
        (4, "Детская"),
        (5, "Прочее"),
    ]
    for prefix, name in defaults:
        Category.objects.get_or_create(prefix=prefix, defaults={"name": name})


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Category",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=120, verbose_name="Название")),
                ("prefix", models.PositiveSmallIntegerField(unique=True, verbose_name="Префикс")),
            ],
            options={
                "verbose_name": "Категория",
                "verbose_name_plural": "Категории",
                "ordering": ["prefix", "name"],
            },
        ),
        migrations.CreateModel(
            name="Location",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=120, verbose_name="Название")),
                ("address", models.CharField(blank=True, max_length=255, verbose_name="Адрес")),
            ],
            options={
                "verbose_name": "Локация",
                "verbose_name_plural": "Локации",
                "ordering": ["name"],
            },
        ),
        migrations.CreateModel(
            name="Book",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("number", models.CharField(blank=True, editable=False, max_length=20, unique=True, verbose_name="Номер")),
                ("title", models.CharField(max_length=255, verbose_name="Название")),
                ("author", models.CharField(blank=True, max_length=255, verbose_name="Автор")),
                ("year", models.PositiveSmallIntegerField(blank=True, null=True, verbose_name="Год")),
                ("publisher", models.CharField(blank=True, max_length=255, verbose_name="Издательство")),
                ("language", models.CharField(blank=True, max_length=80, verbose_name="Язык")),
                ("pages", models.PositiveIntegerField(blank=True, null=True, verbose_name="Страниц")),
                ("isbn", models.CharField(blank=True, max_length=32, verbose_name="ISBN")),
                ("status", models.CharField(choices=[("available", "В наличии"), ("checked_out", "Взята"), ("lost", "Потеряна")], default="available", max_length=20, verbose_name="Статус")),
                ("checked_out_to", models.CharField(blank=True, max_length=255, verbose_name="Кто взял")),
                ("checked_out_at", models.DateField(blank=True, null=True, verbose_name="Дата выдачи")),
                ("cover", models.ImageField(blank=True, upload_to="covers/", verbose_name="Обложка")),
                ("file", models.FileField(blank=True, upload_to="ebooks/", verbose_name="Электронная версия")),
                ("qr_code", models.ImageField(blank=True, editable=False, upload_to="qrcodes/", verbose_name="QR-код")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Создано")),
                ("category", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="books", to="library.category", verbose_name="Категория")),
                ("current_location", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="books", to="library.location", verbose_name="Текущая локация")),
            ],
            options={
                "verbose_name": "Книга",
                "verbose_name_plural": "Книги",
                "ordering": ["number", "title"],
            },
        ),
        migrations.CreateModel(
            name="BookMovement",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("moved_by", models.CharField(blank=True, max_length=255, verbose_name="Кто переместил")),
                ("moved_at", models.DateTimeField(auto_now_add=True, verbose_name="Дата перемещения")),
                ("note", models.TextField(blank=True, verbose_name="Примечание")),
                ("book", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="movements", to="library.book", verbose_name="Книга")),
                ("from_location", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="outgoing_movements", to="library.location", verbose_name="Откуда")),
                ("to_location", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="incoming_movements", to="library.location", verbose_name="Куда")),
            ],
            options={
                "verbose_name": "Перемещение",
                "verbose_name_plural": "Перемещения",
                "ordering": ["-moved_at"],
            },
        ),
        migrations.AddIndex(
            model_name="book",
            index=models.Index(fields=["number"], name="library_boo_number_3e3f0d_idx"),
        ),
        migrations.AddIndex(
            model_name="book",
            index=models.Index(fields=["title"], name="library_boo_title_d821b1_idx"),
        ),
        migrations.AddIndex(
            model_name="book",
            index=models.Index(fields=["status"], name="library_boo_status_c338d3_idx"),
        ),
        migrations.RunPython(create_default_categories, migrations.RunPython.noop),
    ]
