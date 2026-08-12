from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.db.models import Q
from datetime import date, timedelta
from django.http import HttpResponse, JsonResponse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
import csv
import json
from .models import Todo, Subtask
from .forms import TodoForm
from .utils import smart_parse_due_date

MAX_BATCH_SIZE = 1000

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
            messages.success(request, 'Account created successfully!')
            return redirect("todo_list")
    else:
        form = UserCreationForm()
    return render(request, "registration/signup.html", {"form": form})

# ---------------------------
# Todo Views (CRUD, List, etc.)
# ---------------------------
@login_required
def todo_list(request):
    tasks = Todo.objects.filter(user=request.user).order_by('order', 'completed', '-priority', 'due_date')
    query = request.GET.get('q')
    if query:
        tasks = tasks.filter(
            Q(title__icontains=query) |
            Q(description__icontains=query) |
            Q(tags__icontains=query)
        )
    priority = request.GET.get('priority')
    if priority:
        tasks = tasks.filter(priority=priority)
    category = request.GET.get('category')
    if category:
        tasks = tasks.filter(category=category)
    return render(request, "polls/todo_list.html", {
        "tasks": tasks,
        "today": date.today()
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
            messages.success(request, 'Task added!')
            return redirect("todo_list")
    else:
        form = TodoForm()
    return render(request, "polls/todo_form.html", {"form": form, "title": "Add Task"})

@login_required
def todo_edit(request, pk):
    todo = get_object_or_404(Todo, pk=pk, user=request.user)
    if request.method == "POST":
        form = TodoForm(request.POST, instance=todo)
        if form.is_valid():
            form.save()
            messages.success(request, 'Task updated!')
            return redirect("todo_list")
    else:
        form = TodoForm(instance=todo)
    return render(request, "polls/todo_form.html", {"form": form, "title": "Edit Task"})

@login_required
@require_POST
def todo_delete(request, pk):
    todo = get_object_or_404(Todo, pk=pk, user=request.user)
    todo.delete()
    messages.success(request, 'Task deleted!')
    return redirect("todo_list")

@login_required
@require_POST
def toggle_complete(request, pk):
    todo = get_object_or_404(Todo, pk=pk, user=request.user)
    todo.completed = not todo.completed
    todo.save()
    status = 'completed' if todo.completed else 'incomplete'
    messages.success(request, f'Task marked {status}.')
    return redirect("todo_list")

@login_required
@require_POST
def toggle_theme(request):
    current = request.session.get('theme', 'light')
    request.session['theme'] = 'dark' if current == 'light' else 'light'
    referer = request.META.get('HTTP_REFERER', '')
    if referer and url_has_allowed_host_and_scheme(
        referer, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(referer)
    return redirect('todo_list')

# ---------------------------
# Drag & Drop Reorder
# ---------------------------
@login_required
@require_POST
def reorder_tasks(request):
    order_ids = []
    for raw_id in request.POST.get('task_order', '').split(',')[:MAX_BATCH_SIZE]:
        try:
            order_ids.append(int(raw_id))
        except ValueError:
            continue
    for idx, tid in enumerate(order_ids):
        Todo.objects.filter(id=tid, user=request.user).update(order=idx)
    messages.success(request, 'Task order saved!')
    return redirect('todo_list')

# ---------------------------
# Export CSV
# ---------------------------
@login_required
def export_tasks(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="my_tasks.csv"'
    writer = csv.writer(response)
    writer.writerow(['Title', 'Description', 'Priority', 'Due Date', 'Completed', 'Category', 'Tags'])
    tasks = Todo.objects.filter(user=request.user).order_by('order')
    for task in tasks:
        writer.writerow([task.title, task.description, task.priority, task.due_date, task.completed, task.category, task.tags])
    return response

# ---------------------------
# Voice Add (Feature #6)
# ---------------------------
@login_required
@require_POST
def voice_add(request):
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({'status': 'error', 'message': 'Invalid JSON body'}, status=400)
    if not isinstance(data, dict):
        return JsonResponse({'status': 'error', 'message': 'Invalid JSON body'}, status=400)
    text = data.get('text')
    if not isinstance(text, str) or not text.strip():
        return JsonResponse({'status': 'error', 'message': 'A non-empty "text" field is required'}, status=400)
    text = text.strip()[:200]
    todo = Todo(user=request.user, title=text)
    due_date = smart_parse_due_date(text)
    if due_date:
        todo.due_date = due_date
    todo.save()
    return JsonResponse({'status': 'ok'})

# ---------------------------
# Batch Operations (Feature #7)
# ---------------------------
@login_required
@require_POST
def batch_action(request):
    action = request.POST.get('action')
    task_ids = []
    for raw_id in request.POST.getlist('task_ids')[:MAX_BATCH_SIZE]:
        try:
            task_ids.append(int(raw_id))
        except ValueError:
            continue
    if not task_ids:
        messages.warning(request, 'No tasks selected.')
        return redirect('todo_list')
    if action == 'delete':
        Todo.objects.filter(id__in=task_ids, user=request.user).delete()
        messages.success(request, f'{len(task_ids)} task(s) deleted.')
    elif action == 'complete':
        Todo.objects.filter(id__in=task_ids, user=request.user, completed=False).update(completed=True)
        messages.success(request, f'{len(task_ids)} task(s) marked complete.')
    elif action == 'incomplete':
        Todo.objects.filter(id__in=task_ids, user=request.user, completed=True).update(completed=False)
        messages.success(request, f'{len(task_ids)} task(s) marked incomplete.')
    return redirect('todo_list')

# ---------------------------
# Calendar View (Feature #3)
# ---------------------------
@login_required
def calendar_view(request):
    return render(request, 'polls/calendar.html')

@login_required
def calendar_data(request):
    tasks = Todo.objects.filter(user=request.user)
    events = []
    for task in tasks:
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
    tasks = Todo.objects.filter(user=request.user)
    total = tasks.count()
    completed = tasks.filter(completed=True).count()
    pending = total - completed
    priority_counts = {
        'High': tasks.filter(priority='High').count(),
        'Medium': tasks.filter(priority='Medium').count(),
        'Low': tasks.filter(priority='Low').count(),
    }
    category_counts = {}
    for cat in ['Work', 'Personal', 'Shopping']:
        category_counts[cat] = tasks.filter(category=cat).count()
    return JsonResponse({
        'total': total,
        'completed': completed,
        'pending': pending,
        'priority': priority_counts,
        'category': category_counts,
    })