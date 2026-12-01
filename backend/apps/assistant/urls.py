from django.urls import path

from . import views

urlpatterns = [
    path("assistant/status/", views.AssistantStatusView.as_view(), name="assistant-status"),
    path("assistant/conversations/", views.ConversationListView.as_view(), name="conversation-list"),
    path("assistant/conversations/<int:pk>/", views.ConversationDetailView.as_view(), name="conversation-detail"),
    path("assistant/conversations/<int:pk>/messages/", views.MessageCreateView.as_view(), name="conversation-messages"),
    path("assistant/transcribe/", views.TranscribeView.as_view(), name="assistant-transcribe"),
    path("practice/", views.PracticeGenerateView.as_view(), name="practice-generate"),
    path("practice/<int:pk>/", views.PracticeDetailView.as_view(), name="practice-detail"),
    path("practice/<int:pk>/answer/", views.PracticeAnswerView.as_view(), name="practice-answer"),
    path("practice/<int:pk>/review/", views.PracticeReviewView.as_view(), name="practice-review"),
    path("questions/<slug:slug>/check-answer/", views.AnswerCheckView.as_view(), name="question-check-answer"),
]
