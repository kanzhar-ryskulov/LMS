from django import forms

from .models import Book


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = [
            "title",
            "author",
            "year",
            "publisher",
            "language",
            "pages",
            "isbn",
            "category",
            "current_location",
            "status",
            "checked_out_to",
            "checked_out_at",
            "cover",
            "file",
        ]
        widgets = {
            "checked_out_at": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css_class = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            if isinstance(field.widget, forms.ClearableFileInput):
                css_class = "form-control"
            field.widget.attrs.setdefault("class", css_class)
