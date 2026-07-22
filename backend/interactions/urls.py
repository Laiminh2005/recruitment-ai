from django.urls import path

from .views import (
    upload_audio,
    list_interactions,
    get_interaction_detail,
    get_interaction_status,
)

urlpatterns = [
    path("", list_interactions, name="list_interactions"),
    path("upload-audio/", upload_audio, name="upload_audio"),
    path("<str:interaction_id>/", get_interaction_detail, name="get_interaction_detail"),
    path("<str:interaction_id>/status/", get_interaction_status, name="get_interaction_status"),
]