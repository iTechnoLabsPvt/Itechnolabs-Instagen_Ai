from django.urls import re_path
from chatbot.consumers import ChatBotConsumer

websocket_urlpatterns = [
    re_path(r'ws/chatbot/$', ChatBotConsumer.as_asgi()),
]
