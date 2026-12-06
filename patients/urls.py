from django.urls import path
from . import views

app_name = 'patients'

urlpatterns = [
    path('', views.patient_list_view, name='list'),
    path('add/', views.patient_create_view, name='create'),
    path('api/voice-settings/', views.voice_settings_api_view, name='api_voice_settings'),
    path('<int:patient_id>/', views.patient_detail_view, name='detail'),
    path('<int:patient_id>/edit/', views.patient_edit_view, name='edit'),
    path('<int:patient_id>/unlink/', views.patient_remove_relationship_view, name='unlink'),
]
