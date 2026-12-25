from django.urls import path
from django.views.generic import RedirectView

from . import views

urlpatterns = [
    path('', RedirectView.as_view(pattern_name='home')),
    path('chat/', views.home, name='home'),
    path('chat/create/', views.create_room, name='create_room'),
    path('chat/join/', views.join_room, name='join_room'),
    path('chat/<slug:code>/', views.chat_room, name='chat_room'),
]
