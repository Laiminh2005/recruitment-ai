from django.urls import path

from .views import (
    get_transcript_detail,
    get_transcript_by_interaction,
)

urlpatterns = [
    path("<str:transcript_id>/", get_transcript_detail, name="get_transcript_detail"),
    path("by-interaction/<str:interaction_id>/", get_transcript_by_interaction, name="get_transcript_by_interaction"),
]