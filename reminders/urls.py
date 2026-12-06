from django.urls import path
from . import views

app_name = 'reminders'

urlpatterns = [
    # Caregiver views
    path('', views.reminder_list_view, name='caregiver_list'),
    path('add/', views.reminder_create_view, name='create'),
    path('<int:reminder_id>/edit/', views.reminder_edit_view, name='edit'),
    path('<int:reminder_id>/delete/', views.reminder_delete_view, name='delete'),
    
    # Patient "My Today" view
    path('today/', views.my_today_view, name='today'),
    
    # Universal completion endpoint
    path('<int:reminder_id>/complete/', views.reminder_complete_view, name='complete'),
]
