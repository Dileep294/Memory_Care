from django.urls import path
from . import views

app_name = 'analytics'

urlpatterns = [
    path('', views.analytics_dashboard_view, name='dashboard'),
    path('patient/<int:patient_id>/', views.analytics_dashboard_view, name='patient_dashboard'),
    path('api/chart-data/', views.chart_data_api_view, name='chart_data_api'),
]
