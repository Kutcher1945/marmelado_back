from django.urls import path
from .views import ChatSessionListCreateView, ChatSessionDetailView, SendMessageView

urlpatterns = [
    path('sessions/', ChatSessionListCreateView.as_view(), name='chat-sessions'),
    path('sessions/<int:pk>/', ChatSessionDetailView.as_view(), name='chat-session-detail'),
    path('sessions/<int:session_id>/messages/', SendMessageView.as_view(), name='chat-send'),
]
