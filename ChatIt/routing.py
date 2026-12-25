from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    re_path(r'^ws/chat/(?P<code>[a-z0-9-]+)/(?P<username>\w{1,30})/$', consumers.ChatConsumer.as_asgi()),
    re_path(r'^ws/online/(?P<code>[a-z0-9-]+)/$', consumers.OnlineUsersConsumer.as_asgi()),
]
