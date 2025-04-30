from django.urls import path
from chat.views import (
    index,
    chat_api,
    chat_history,
    ChatSummaryEditView,
)

urlpatterns = [
    path('', index, name='chat_index'),
    path('api/', chat_api, name='chat_api'),
    path('<str:session_key>/', index, name='chat_session'),
    path('api/chat/history/<str:session_key>/', chat_history, name='chat_history'),
    path('edit-summary/<str:session_key>/', ChatSummaryEditView.as_view(), name='edit_summary_page'),
]
