from django import forms
from .models import Todo

class TodoForm(forms.ModelForm):
    due_date = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))

    class Meta:
        model = Todo
        fields = ["title", "description", "priority", "due_date", "category", "tags"]