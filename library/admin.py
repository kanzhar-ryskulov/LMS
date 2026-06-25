from django.contrib import admin

from .models import Book, BookMovement, Category, Location


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("prefix", "name", "book_count")
    search_fields = ("name",)
    ordering = ("prefix",)

    @admin.display(description="Книг")
    def book_count(self, obj):
        return obj.books.count()


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ("name", "address", "book_count")
    search_fields = ("name", "address")

    @admin.display(description="Книг")
    def book_count(self, obj):
        return obj.books.count()


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("number", "title", "author", "category", "current_location", "status", "created_at")
    list_filter = ("category", "current_location", "status", "language")
    search_fields = ("number", "title", "author", "isbn", "publisher")
    readonly_fields = ("number", "qr_code", "created_at")
    date_hierarchy = "created_at"
    fieldsets = (
        ("Основное", {"fields": ("number", "title", "author", "category", "current_location", "status")}),
        ("Издание", {"fields": ("year", "publisher", "language", "pages", "isbn")}),
        ("Выдача", {"fields": ("checked_out_to", "checked_out_at")}),
        ("Файлы", {"fields": ("cover", "file", "qr_code")}),
        ("Служебное", {"fields": ("created_at",)}),
    )


@admin.register(BookMovement)
class BookMovementAdmin(admin.ModelAdmin):
    list_display = ("book", "from_location", "to_location", "moved_by", "moved_at")
    list_filter = ("from_location", "to_location", "moved_at")
    search_fields = ("book__number", "book__title", "moved_by", "note")
    readonly_fields = ("moved_at",)
