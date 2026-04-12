from django.urls import path
from . import views

urlpatterns = [
    path('', views.todo_list, name='todo_list'),
    path('add/', views.todo_add, name='todo_add'),
    path('edit/<int:pk>/', views.todo_edit, name='todo_edit'),
    path('delete/<int:pk>/', views.todo_delete, name='todo_delete'),
    path('toggle/<int:pk>/', views.toggle_complete, name='toggle_complete'),
    path('toggle-theme/', views.toggle_theme, name='toggle_theme'),
    path('reorder/', views.reorder_tasks, name='reorder_tasks'),
    path('export/', views.export_tasks, name='export_tasks'),
    path('voice-add/', views.voice_add, name='voice_add'),
    path('batch/', views.batch_action, name='batch_action'),
    path('calendar/', views.calendar_view, name='calendar'),
    path('calendar/data/', views.calendar_data, name='calendar_data'),
    path('analytics/', views.analytics_view, name='analytics'),
    path('analytics/data/', views.analytics_data, name='analytics_data'),
]