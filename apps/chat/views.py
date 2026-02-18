from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analysis.models import AnalysisResult
from apps.users.models import UserProfile
from core.mistral_service import MistralService
from .models import ChatSession, ChatMessage
from .serializers import (
    ChatSessionSerializer,
    ChatSessionListSerializer,
    SendMessageSerializer,
)

MAX_HISTORY_MESSAGES = 20  # Keep last N messages as context


class ChatSessionListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/chat/sessions/      — list user's sessions
    POST /api/chat/sessions/      — create new session
    """
    permission_classes = (permissions.IsAuthenticated,)

    def get_serializer_class(self):
        if self.request.method == 'GET':
            return ChatSessionListSerializer
        return ChatSessionSerializer

    def get_queryset(self):
        return ChatSession.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ChatSessionDetailView(generics.RetrieveDestroyAPIView):
    """GET/DELETE /api/chat/sessions/<id>/"""
    serializer_class = ChatSessionSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        return ChatSession.objects.filter(user=self.request.user)


class SendMessageView(APIView):
    """
    POST /api/chat/sessions/<id>/messages/

    Body: { "message": "..." }
    Returns: { "reply": "...", "message_id": ... }
    """
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, session_id):
        # Validate session ownership
        try:
            session = ChatSession.objects.get(id=session_id, user=request.user)
        except ChatSession.DoesNotExist:
            return Response({'detail': 'Сессия не найдена.'}, status=status.HTTP_404_NOT_FOUND)

        serializer = SendMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user_message = serializer.validated_data['message']

        # Save user message
        ChatMessage.objects.create(session=session, role='user', content=user_message)

        # Build conversation history for context window
        recent = session.messages.order_by('-created_at')[:MAX_HISTORY_MESSAGES]
        history = [
            {'role': m.role, 'content': m.content}
            for m in reversed(recent)
            if m.content != user_message  # exclude the message we just saved
        ]

        # Build profile context
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        latest_analysis = (
            AnalysisResult.objects.filter(user=request.user)
            .order_by('-created_at')
            .first()
        )

        try:
            svc = MistralService()
            profile_context = svc.build_profile_context(profile, latest_analysis)
            reply = svc.chat(
                user_message=user_message,
                history=history,
                profile_context=profile_context,
            )
        except Exception as exc:
            return Response(
                {'detail': f'Ошибка AI-сервиса: {str(exc)}'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        # Save assistant reply
        assistant_msg = ChatMessage.objects.create(
            session=session, role='assistant', content=reply
        )

        # Auto-set title on first message
        if not session.title:
            session.title = user_message[:80]
            session.save(update_fields=['title'])

        return Response({'reply': reply, 'message_id': assistant_msg.id})
