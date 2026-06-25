from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import BookForm
from .models import Book, BookMovement, Category, Location


@login_required
def dashboard(request):
    context = {
        "total_books": Book.objects.count(),
        "available_books": Book.objects.filter(status=Book.Status.AVAILABLE).count(),
        "checked_out_books": Book.objects.filter(status=Book.Status.CHECKED_OUT).count(),
        "lost_books": Book.objects.filter(status=Book.Status.LOST).count(),
        "categories": Category.objects.annotate(total=Count("books")),
        "locations": Location.objects.annotate(total=Count("books")),
    }
    return render(request, "library/dashboard.html", context)


class BookListView(LoginRequiredMixin, ListView):
    model = Book
    template_name = "library/book_list.html"
    context_object_name = "books"
    paginate_by = 20

    def get_queryset(self):
        queryset = (
            Book.objects.select_related("category", "current_location")
            .all()
            .order_by("number")
        )
        query = self.request.GET.get("q", "").strip()
        category = self.request.GET.get("category", "").strip()
        location = self.request.GET.get("location", "").strip()
        status = self.request.GET.get("status", "").strip()

        if query:
            queryset = queryset.filter(
                Q(number__icontains=query)
                | Q(title__icontains=query)
                | Q(author__icontains=query)
                | Q(isbn__icontains=query)
            )
        if category:
            queryset = queryset.filter(category_id=category)
        if location:
            queryset = queryset.filter(current_location_id=location)
        if status:
            queryset = queryset.filter(status=status)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = Category.objects.all()
        context["locations"] = Location.objects.all()
        context["statuses"] = Book.Status.choices
        return context


class BookDetailView(DetailView):
    model = Book
    template_name = "library/book_detail.html"
    context_object_name = "book"

    def get_queryset(self):
        return Book.objects.select_related("category", "current_location")


class BookCreateView(LoginRequiredMixin, CreateView):
    model = Book
    form_class = BookForm
    template_name = "library/book_form.html"


class BookUpdateView(LoginRequiredMixin, UpdateView):
    model = Book
    form_class = BookForm
    template_name = "library/book_form.html"


class BookDeleteView(LoginRequiredMixin, DeleteView):
    model = Book
    template_name = "library/book_confirm_delete.html"
    success_url = reverse_lazy("library:book_list")


class BookHistoryView(LoginRequiredMixin, DetailView):
    model = Book
    template_name = "library/book_history.html"
    context_object_name = "book"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["movements"] = self.object.movements.select_related("from_location", "to_location")
        return context


class LocationListView(LoginRequiredMixin, ListView):
    model = Location
    template_name = "library/location_list.html"
    context_object_name = "locations"

    def get_queryset(self):
        return Location.objects.annotate(total=Count("books")).order_by("name")


class LocationDetailView(LoginRequiredMixin, DetailView):
    model = Location
    template_name = "library/location_detail.html"
    context_object_name = "location"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["books"] = self.object.books.select_related("category").order_by("number")
        return context


@login_required
def download_qr(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if not book.qr_code:
        raise Http404("QR-код ещё не создан")
    return FileResponse(book.qr_code.open("rb"), as_attachment=True, filename=f"{book.number}.png")


@require_POST
@login_required
def checkout_book(request, pk):
    book = get_object_or_404(Book, pk=pk)
    checked_out_to = request.POST.get("checked_out_to", "").strip()
    book.status = Book.Status.CHECKED_OUT
    book.checked_out_to = checked_out_to
    book.checked_out_at = timezone.localdate()
    book.save(update_fields=["status", "checked_out_to", "checked_out_at"])
    messages.success(request, "Книга отмечена как выданная.")
    return redirect(book)


@require_POST
@login_required
def return_book(request, pk):
    book = get_object_or_404(Book, pk=pk)
    book.status = Book.Status.AVAILABLE
    book.checked_out_to = ""
    book.checked_out_at = None
    book.save(update_fields=["status", "checked_out_to", "checked_out_at"])
    messages.success(request, "Книга отмечена как возвращённая.")
    return redirect(book)


@login_required
def qr_print(request):
    books = Book.objects.exclude(qr_code="").order_by("number")
    return render(request, "library/qr_print.html", {"books": books})


@login_required
def stats(request):
    return dashboard(request)
