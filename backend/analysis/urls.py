from django.urls import path

from .views import (
    get_analysis_detail,
    get_analysis_by_interaction,
)

urlpatterns = [
    path("<str:analysis_id>/", get_analysis_detail, name="get_analysis_detail"),
    path("by-interaction/<str:interaction_id>/", get_analysis_by_interaction, name="get_analysis_by_interaction"),
]