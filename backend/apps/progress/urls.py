from django.urls import path

from . import views

urlpatterns = [
    path("questions/<slug:slug>/attempt/", views.QuestionAttemptView.as_view(), name="question-attempt"),
    path("questions/<slug:slug>/answer/", views.QuestionAnswerView.as_view(), name="question-answer"),
    path("questions/<slug:slug>/progress/", views.QuestionProgressView.as_view(), name="question-progress"),
    path("questions/<slug:slug>/submissions/", views.SubmissionListView.as_view(), name="question-submissions"),
    path("questions/<slug:slug>/submissions/<int:pk>/review/", views.SubmissionReviewView.as_view(), name="submission-review"),
    path("questions/<slug:slug>/submissions/<int:pk>/explain/", views.SubmissionExplainView.as_view(), name="submission-explain"),
    path("progress/heatmap/", views.HeatmapView.as_view(), name="progress-heatmap"),
    path("progress/revisits/", views.RevisitListView.as_view(), name="progress-revisits"),
    path("questions/<slug:slug>/revisit/", views.QuestionRevisitView.as_view(), name="question-revisit"),
    path("progress/summary/", views.SummaryView.as_view(), name="progress-summary"),
    path("progress/activity/", views.ActivityView.as_view(), name="progress-activity"),
    path("progress/recent/", views.RecentView.as_view(), name="progress-recent"),
    path("progress/plan/", views.PlanView.as_view(), name="progress-plan"),
    path("progress/insights/", views.InsightsView.as_view(), name="progress-insights"),
]
