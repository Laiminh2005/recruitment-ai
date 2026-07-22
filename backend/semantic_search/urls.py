from django.urls import path

from .views import search_transcripts

urlpatterns = [
    path("transcripts/", search_transcripts, name="search_transcripts"),
]