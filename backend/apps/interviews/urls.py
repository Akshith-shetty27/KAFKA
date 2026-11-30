from django.urls import path

from . import views

step = "interviews/<int:pk>/steps/<int:step_pk>"

urlpatterns = [
    path("interviews/", views.InterviewListView.as_view(), name="interview-list"),
    path("interviews/<int:pk>/", views.InterviewDetailView.as_view(), name="interview-detail"),
    path("interviews/<int:pk>/finish/", views.FinishView.as_view(), name="interview-finish"),
    path(f"{step}/answer/", views.StepActionView.as_view(action="answer"), name="interview-step-answer"),
    path(f"{step}/followup/", views.StepActionView.as_view(action="followup"), name="interview-step-followup"),
    path(f"{step}/code/", views.StepActionView.as_view(action="code"), name="interview-step-code"),
    path(f"{step}/skip/", views.StepActionView.as_view(action="skip"), name="interview-step-skip"),
    path(f"{step}/speech/", views.StepSpeechView.as_view(), name="interview-step-speech"),
]
