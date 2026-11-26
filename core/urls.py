"""Central URL configuration for KanMind."""
from django.contrib import admin
from django.urls import include, path


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('users_app.api.urls')),
    path('api/', include('boards_app.api.urls')),
    path('api/', include('tasks_app.api.urls')),
]
