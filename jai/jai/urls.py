#from django.contrib import admin
from django.urls import path, include
from polls import views as polls_views
from django.shortcuts import redirect

urlpatterns = [
    #path('admin/', admin.site.urls),
    path('polls/', include('polls.urls')),               # todo app
    path('accounts/', include('django.contrib.auth.urls')),
    path('accounts/signup/', polls_views.signup, name='signup'),
    path('', lambda request: redirect('todo_list')),     # root → todo list
]