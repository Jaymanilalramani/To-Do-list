# polls/utils.py
from datetime import date, timedelta
import re

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect

from .models import Todo

CSV_COLUMNS = [
    ('Title', 'title'),
    ('Description', 'description'),
    ('Priority', 'priority'),
    ('Due Date', 'due_date'),
    ('Completed', 'completed'),
    ('Category', 'category'),
    ('Tags', 'tags'),
]


def smart_parse_due_date(text):
    text = text.lower()
    today = date.today()
    if 'today' in text:
        return today
    if 'tomorrow' in text:
        return today + timedelta(days=1)
    days = ['monday','tuesday','wednesday','thursday','friday','saturday','sunday']
    for i, day in enumerate(days):
        if f'next {day}' in text:
            days_ahead = (i - today.weekday()) % 7
            if days_ahead == 0: days_ahead = 7
            return today + timedelta(days=days_ahead)
    match = re.search(r'in (\d+) days?', text)
    if match:
        return today + timedelta(days=int(match.group(1)))
    return None


def user_todos(request):
    """All todos belonging to the requesting user."""
    return Todo.objects.filter(user=request.user)


def get_user_todo(request, pk):
    """A single todo owned by the requesting user, or 404."""
    return get_object_or_404(Todo, pk=pk, user=request.user)


def redirect_with_message(request, message, level=messages.SUCCESS, to='todo_list'):
    """Attach a flash message and redirect (defaults to the task list)."""
    messages.add_message(request, level, message)
    return redirect(to)


def csv_header():
    return [label for label, _ in CSV_COLUMNS]


def csv_row(task):
    return [getattr(task, field) for _, field in CSV_COLUMNS]


def count_by_choice(tasks, field, choices):
    """Map each choice value of ``field`` to the number of matching tasks."""
    return {value: tasks.filter(**{field: value}).count() for value, _ in choices}
