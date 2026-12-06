from django.urls import path
from . import views

app_name = 'ai_engine'

urlpatterns = [
    path('insights/', views.caregiver_adaptive_insights_view, name='insights'),
    path('insights/patient/<int:patient_id>/', views.caregiver_adaptive_insights_view, name='patient_insights'),
    path('api/recommendation/', views.adaptive_recommendation_api_view, name='api_recommendation'),
    path('alerts/<int:alert_id>/read/', views.mark_alert_read_view, name='mark_alert_read'),
    path('alerts/<int:alert_id>/resolve/', views.resolve_alert_view, name='resolve_alert'),
]
