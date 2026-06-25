from django.urls import path

from . import views


app_name = "library"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("books/", views.BookListView.as_view(), name="book_list"),
    path("books/add/", views.BookCreateView.as_view(), name="book_add"),
    path("books/<int:pk>/", views.BookDetailView.as_view(), name="book_detail"),
    path("books/<int:pk>/edit/", views.BookUpdateView.as_view(), name="book_edit"),
    path("books/<int:pk>/delete/", views.BookDeleteView.as_view(), name="book_delete"),
    path("books/<int:pk>/qr/", views.download_qr, name="book_qr"),
    path("books/<int:pk>/checkout/", views.checkout_book, name="book_checkout"),
    path("books/<int:pk>/return/", views.return_book, name="book_return"),
    path("books/<int:pk>/history/", views.BookHistoryView.as_view(), name="book_history"),
    path("locations/", views.LocationListView.as_view(), name="location_list"),
    path("locations/<int:pk>/", views.LocationDetailView.as_view(), name="location_detail"),
    path("qr/print/", views.qr_print, name="qr_print"),
    path("stats/", views.stats, name="stats"),
]
