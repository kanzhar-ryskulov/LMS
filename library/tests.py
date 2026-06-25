from django.core.files.storage import default_storage
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from .models import Book, BookMovement, Category, Location


@override_settings(MEDIA_ROOT="/tmp/booktrack-test-media")
class BookModelTests(TestCase):
    def setUp(self):
        self.category, _ = Category.objects.get_or_create(prefix=1, defaults={"name": "Литература"})
        self.other_category, _ = Category.objects.get_or_create(prefix=2, defaults={"name": "Религиозная"})
        self.location = Location.objects.create(name="Дом 1")
        self.other_location = Location.objects.create(name="Дом 2")

    def tearDown(self):
        for book in Book.objects.exclude(qr_code=""):
            if default_storage.exists(book.qr_code.name):
                default_storage.delete(book.qr_code.name)

    def test_book_number_is_generated_inside_category(self):
        first = Book.objects.create(title="Первая", category=self.category, current_location=self.location)
        second = Book.objects.create(title="Вторая", category=self.category, current_location=self.location)
        other = Book.objects.create(title="Другая", category=self.other_category, current_location=self.location)

        self.assertEqual(first.number, "1-0001")
        self.assertEqual(second.number, "1-0002")
        self.assertEqual(other.number, "2-0001")

    def test_book_number_does_not_change_after_category_change(self):
        book = Book.objects.create(title="Книга", category=self.category, current_location=self.location)
        book.category = self.other_category
        book.save()

        book.refresh_from_db()
        self.assertEqual(book.number, "1-0001")

    def test_initial_and_changed_location_create_movements(self):
        book = Book.objects.create(title="Книга", category=self.category, current_location=self.location)
        book.current_location = self.other_location
        book.save()

        movements = BookMovement.objects.filter(book=book).order_by("moved_at")
        self.assertEqual(movements.count(), 2)
        self.assertIsNone(movements[0].from_location)
        self.assertEqual(movements[0].to_location, self.location)
        self.assertEqual(movements[1].from_location, self.location)
        self.assertEqual(movements[1].to_location, self.other_location)

    def test_qr_code_is_generated_with_stable_book_url(self):
        book = Book.objects.create(title="Книга", category=self.category, current_location=self.location)

        self.assertTrue(book.qr_code.name.endswith("1-0001.png"))
        self.assertTrue(default_storage.exists(book.qr_code.name))


@override_settings(MEDIA_ROOT="/tmp/booktrack-test-media", ALLOWED_HOSTS=["testserver"])
class BookStatusViewTests(TestCase):
    def setUp(self):
        self.category, _ = Category.objects.get_or_create(prefix=1, defaults={"name": "Литература"})
        self.location = Location.objects.create(name="Дом 1")
        self.book = Book.objects.create(
            title="Книга",
            category=self.category,
            current_location=self.location,
        )
        self.user = get_user_model().objects.create_user(
            username="librarian",
            password="pass12345",
        )
        self.client.force_login(self.user)

    def tearDown(self):
        for book in Book.objects.exclude(qr_code=""):
            if default_storage.exists(book.qr_code.name):
                default_storage.delete(book.qr_code.name)

    def test_checkout_marks_book_as_checked_out(self):
        response = self.client.post(
            f"/books/{self.book.pk}/checkout/",
            {"checked_out_to": "Байтур"},
        )

        self.book.refresh_from_db()
        self.assertRedirects(response, self.book.get_absolute_url())
        self.assertEqual(self.book.status, Book.Status.CHECKED_OUT)
        self.assertEqual(self.book.checked_out_to, "Байтур")
        self.assertIsNotNone(self.book.checked_out_at)

    def test_return_marks_book_as_available(self):
        self.book.status = Book.Status.CHECKED_OUT
        self.book.checked_out_to = "Байтур"
        self.book.save()

        response = self.client.post(f"/books/{self.book.pk}/return/")

        self.book.refresh_from_db()
        self.assertRedirects(response, self.book.get_absolute_url())
        self.assertEqual(self.book.status, Book.Status.AVAILABLE)
        self.assertEqual(self.book.checked_out_to, "")
        self.assertIsNone(self.book.checked_out_at)


@override_settings(MEDIA_ROOT="/tmp/booktrack-test-media", ALLOWED_HOSTS=["testserver"])
class PublicBookDetailTests(TestCase):
    def setUp(self):
        self.category, _ = Category.objects.get_or_create(prefix=1, defaults={"name": "Литература"})
        self.location = Location.objects.create(name="Дом 1")
        self.book = Book.objects.create(
            title="Публичная книга",
            category=self.category,
            current_location=self.location,
        )

    def tearDown(self):
        for book in Book.objects.exclude(qr_code=""):
            if default_storage.exists(book.qr_code.name):
                default_storage.delete(book.qr_code.name)

    def test_anonymous_user_can_view_book_detail_without_crud_actions(self):
        response = self.client.get(self.book.get_absolute_url())

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Публичная книга")
        self.assertNotContains(response, "Редактировать")
        self.assertNotContains(response, "Удалить")
        self.assertNotContains(response, "Взята")
        self.assertNotContains(response, "Возвращена")

    def test_anonymous_user_is_redirected_from_management_pages_to_login(self):
        protected_urls = [
            "/",
            "/books/",
            f"/books/{self.book.pk}/edit/",
            f"/books/{self.book.pk}/delete/",
            f"/books/{self.book.pk}/history/",
            f"/books/{self.book.pk}/qr/",
            "/locations/",
            "/qr/print/",
        ]

        for url in protected_urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertRedirects(response, f"/accounts/login/?next={url}", fetch_redirect_response=False)

    def test_anonymous_user_cannot_change_book_status(self):
        response = self.client.post(
            f"/books/{self.book.pk}/checkout/",
            {"checked_out_to": "Байтур"},
        )

        self.book.refresh_from_db()
        self.assertRedirects(
            response,
            f"/accounts/login/?next=/books/{self.book.pk}/checkout/",
            fetch_redirect_response=False,
        )
        self.assertEqual(self.book.status, Book.Status.AVAILABLE)
