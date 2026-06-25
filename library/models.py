from io import BytesIO

import qrcode
from django.conf import settings
from django.core.files.base import ContentFile
from django.db import models, transaction
from django.db.models import Max
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.urls import reverse


class Category(models.Model):
    name = models.CharField("Название", max_length=120)
    prefix = models.PositiveSmallIntegerField("Префикс", unique=True)

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        ordering = ["prefix", "name"]

    def __str__(self):
        return f"{self.prefix} - {self.name}"


class Location(models.Model):
    name = models.CharField("Название", max_length=120)
    address = models.CharField("Адрес", max_length=255, blank=True)

    class Meta:
        verbose_name = "Локация"
        verbose_name_plural = "Локации"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Book(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "available", "В наличии"
        CHECKED_OUT = "checked_out", "Взята"
        LOST = "lost", "Потеряна"

    number = models.CharField("Номер", max_length=20, unique=True, blank=True, editable=False)
    title = models.CharField("Название", max_length=255)
    author = models.CharField("Автор", max_length=255, blank=True)
    year = models.PositiveSmallIntegerField("Год", null=True, blank=True)
    publisher = models.CharField("Издательство", max_length=255, blank=True)
    language = models.CharField("Язык", max_length=80, blank=True)
    pages = models.PositiveIntegerField("Страниц", null=True, blank=True)
    isbn = models.CharField("ISBN", max_length=32, blank=True)
    category = models.ForeignKey(
        Category,
        verbose_name="Категория",
        on_delete=models.PROTECT,
        related_name="books",
    )
    current_location = models.ForeignKey(
        Location,
        verbose_name="Текущая локация",
        on_delete=models.PROTECT,
        related_name="books",
    )
    status = models.CharField(
        "Статус",
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE,
    )
    checked_out_to = models.CharField("Кто взял", max_length=255, blank=True)
    checked_out_at = models.DateField("Дата выдачи", null=True, blank=True)
    cover = models.ImageField("Обложка", upload_to="covers/", blank=True)
    file = models.FileField("Электронная версия", upload_to="ebooks/", blank=True)
    qr_code = models.ImageField("QR-код", upload_to="qrcodes/", blank=True, editable=False)
    created_at = models.DateTimeField("Создано", auto_now_add=True)

    class Meta:
        verbose_name = "Книга"
        verbose_name_plural = "Книги"
        ordering = ["number", "title"]
        indexes = [
            models.Index(fields=["number"]),
            models.Index(fields=["title"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self):
        return f"{self.number or 'без номера'} - {self.title}"

    def get_absolute_url(self):
        return reverse("library:book_detail", kwargs={"pk": self.pk})

    def save(self, *args, **kwargs):
        if not self.number:
            with transaction.atomic():
                last_number = (
                    Book.objects.select_for_update()
                    .filter(category=self.category, number__startswith=f"{self.category.prefix}-")
                    .aggregate(max_number=Max("number"))
                    ["max_number"]
                )
                next_sequence = 1
                if last_number:
                    next_sequence = int(last_number.split("-")[1]) + 1
                self.number = f"{self.category.prefix}-{next_sequence:04d}"
                super().save(*args, **kwargs)
                return
        super().save(*args, **kwargs)


class BookMovement(models.Model):
    book = models.ForeignKey(
        Book,
        verbose_name="Книга",
        on_delete=models.CASCADE,
        related_name="movements",
    )
    from_location = models.ForeignKey(
        Location,
        verbose_name="Откуда",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="outgoing_movements",
    )
    to_location = models.ForeignKey(
        Location,
        verbose_name="Куда",
        on_delete=models.PROTECT,
        related_name="incoming_movements",
    )
    moved_by = models.CharField("Кто переместил", max_length=255, blank=True)
    moved_at = models.DateTimeField("Дата перемещения", auto_now_add=True)
    note = models.TextField("Примечание", blank=True)

    class Meta:
        verbose_name = "Перемещение"
        verbose_name_plural = "Перемещения"
        ordering = ["-moved_at"]

    def __str__(self):
        return f"{self.book} -> {self.to_location}"


@receiver(pre_save, sender=Book)
def remember_previous_location(sender, instance, **kwargs):
    if not instance.pk:
        instance._previous_location_id = None
        return
    instance._previous_location_id = (
        sender.objects.filter(pk=instance.pk)
        .values_list("current_location_id", flat=True)
        .first()
    )


@receiver(post_save, sender=Book)
def create_book_side_effects(sender, instance, created, **kwargs):
    previous_location_id = getattr(instance, "_previous_location_id", None)
    if created or (previous_location_id and previous_location_id != instance.current_location_id):
        BookMovement.objects.create(
            book=instance,
            from_location_id=previous_location_id,
            to_location=instance.current_location,
            note="Первичное размещение" if created else "Смена локации",
        )

    expected_name = f"{instance.number}.png"
    if instance.qr_code and instance.qr_code.name.endswith(expected_name):
        return

    relative_url = instance.get_absolute_url()
    site_url = getattr(settings, "SITE_URL", "").rstrip("/")
    qr_payload = f"{site_url}{relative_url}" if site_url else relative_url

    image = qrcode.make(qr_payload)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    instance.qr_code.save(expected_name, ContentFile(buffer.getvalue()), save=False)
    sender.objects.filter(pk=instance.pk).update(qr_code=instance.qr_code.name)
