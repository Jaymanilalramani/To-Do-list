from django.contrib import admin
from .models import Todo

class TodoAdmin(admin.ModelAdmin):
    list_display = ('title', 'priority', 'due_date', 'completed', 'created_at')
    list_filter = ('priority', 'completed', 'due_date')
    search_fields = ('title', 'description')
    ordering = ('completed', '-priority', 'due_date')

admin.site.register(Todo)