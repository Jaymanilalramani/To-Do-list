from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.db.models import Q
from datetime import date
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
import csv
import json
from .models import Todo
from .forms import TodoForm
from .utils import (
    count_by_choice,
    csv_header,
    csv_row,
    get_user_todo,
    redirect_with_message,
    smart_parse_due_date,
    user_todos,
)

# ---------------------------
# Auth: Signup
# ---------------------------
def signup(request):
    if request.user.is_authenticated:
        return redirect('todo_list')
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect_with_message(request, 'Account created successfully!')
    else:
        form = UserCreationForm()
    return render(request, "registration/signup.html", {"form": form})

# ---------------------------
# Todo Views (CRUD, List, etc.)
# ---------------------------
@login_required
def todo_list(request):
    tasks = user_todos(request).order_by('order', 'completed', '-priority', 'due_date')
    query = request.GET.get('q')
    if query:
        tasks = tasks.filter(
            Q(title__icontains=query) |
            Q(description__icontains=query) |
            Q(tags__icontains=query)
        )
    for field in ('priority', 'category'):
        value = request.GET.get(field)
        if value:
            tasks = tasks.filter(**{field: value})
    return render(request, "polls/todo_list.html", {
        "tasks": tasks,
        "today": date.today(),
        "priority_choices": Todo.PRIORITY_CHOICES,
        "category_choices": Todo.CATEGORY_CHOICES,
    })

@login_required
def todo_add(request):
    if request.method == "POST":
        form = TodoForm(request.POST)
        if form.is_valid():
            todo = form.save(commit=False)
            todo.user = request.user
            # Smart due date from title if not provided
            if not todo.due_date:
                parsed = smart_parse_due_date(todo.title)
                if parsed:
                    todo.due_date = parsed
            todo.save()
            return redirect_with_message(request, 'Task added!')
    else:
        form = TodoForm()
    return render(request, "polls/todo_form.html", {"form": form, "title": "Add Task"})

@login_required
def todo_edit(request, pk):
    todo = get_user_todo(request, pk)
    if request.method == "POST":
        form = TodoForm(request.POST, instance=todo)
        if form.is_valid():
            form.save()
            return redirect_with_message(request, 'Task updated!')
    else:
        form = TodoForm(instance=todo)
    return render(request, "polls/todo_form.html", {"form": form, "title": "Edit Task"})

@login_required
def todo_delete(request, pk):
    todo = get_user_todo(request, pk)
    todo.delete()
    return redirect_with_message(request, 'Task deleted!')

@login_required
def toggle_complete(request, pk):
    todo = get_user_todo(request, pk)
    todo.completed = not todo.completed
    todo.save()
    status = 'completed' if todo.completed else 'incomplete'
    return redirect_with_message(request, f'Task marked {status}.')

@login_required
def toggle_theme(request):
    current = request.session.get('theme', 'light')
    request.session['theme'] = 'dark' if current == 'light' else 'light'
    return redirect(request.META.get('HTTP_REFERER', 'todo_list'))

# ---------------------------
# Drag & Drop Reorder
# ---------------------------
@login_required
@require_POST
def reorder_tasks(request):
    order_ids = request.POST.get('task_order', '').split(',')
    for idx, tid in enumerate(order_ids):
        user_todos(request).filter(id=tid).update(order=idx)
    return redirect_with_message(request, 'Task order saved!')

# ---------------------------
# Export CSV
# ---------------------------
@login_required
def export_tasks(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="my_tasks.csv"'
    writer = csv.writer(response)
    writer.writerow(csv_header())
    for task in user_todos(request).order_by('order'):
        writer.writerow(csv_row(task))
    return response

# ---------------------------
# Voice Add (Feature #6)
# ---------------------------
@csrf_exempt
@login_required
def voice_add(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        text = data.get('text', '')
        due_date = smart_parse_due_date(text)
        todo = Todo(user=request.user, title=text[:200])
        if due_date:
            todo.due_date = due_date
        todo.save()
        return JsonResponse({'status': 'ok'})
    return JsonResponse({'status': 'error', 'message': 'Invalid request'})

# ---------------------------
# Batch Operations (Feature #7)
# ---------------------------
@login_required
@require_POST
def batch_action(request):
    action = request.POST.get('action')
    task_ids = request.POST.getlist('task_ids')
    if not task_ids:
        return redirect_with_message(request, 'No tasks selected.', level=messages.WARNING)
    selected = user_todos(request).filter(id__in=task_ids)
    if action == 'delete':
        selected.delete()
        return redirect_with_message(request, f'{len(task_ids)} task(s) deleted.')
    if action in ('complete', 'incomplete'):
        completed = action == 'complete'
        selected.filter(completed=not completed).update(completed=completed)
        return redirect_with_message(request, f'{len(task_ids)} task(s) marked {action}.')
    return redirect('todo_list')

# ---------------------------
# Calendar View (Feature #3)
# ---------------------------
@login_required
def calendar_view(request):
    return render(request, 'polls/calendar.html')

@login_required
def calendar_data(request):
    events = []
    for task in user_todos(request):
        if task.due_date:
            events.append({
                'id': task.id,
                'title': task.title,
                'start': task.due_date.isoformat(),
                'url': f'/polls/edit/{task.id}/',
                'backgroundColor': '#6a4eff' if not task.completed else '#28a745',
            })
    return JsonResponse(events, safe=False)

# ---------------------------
# Analytics Dashboard (Feature #10)
# ---------------------------
@login_required
def analytics_view(request):
    return render(request, 'polls/analytics.html')

@login_required
def analytics_data(request):
    tasks = user_todos(request)
    total = tasks.count()
    completed = tasks.filter(completed=True).count()
    return JsonResponse({
        'total': total,
        'completed': completed,
        'pending': total - completed,
        'priority': count_by_choice(tasks, 'priority', Todo.PRIORITY_CHOICES),
        'category': count_by_choice(tasks, 'category', Todo.CATEGORY_CHOICES),
    })
