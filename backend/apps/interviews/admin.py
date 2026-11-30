from django.contrib import admin

from .models import InterviewStep, MockInterview


class StepInline(admin.TabularInline):
    model = InterviewStep
    extra = 0
    fields = ["order", "kind", "status", "question"]
    readonly_fields = fields


@admin.register(MockInterview)
class MockInterviewAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "length", "company", "status", "created_at"]
    list_filter = ["status", "length"]
    inlines = [StepInline]
