from django.urls import path
from . import views

app_name = 'memories'

urlpatterns = [
    # Patient Views
    path('people/', views.patient_people_view, name='patient_people'),
    path('stories/', views.patient_stories_view, name='patient_stories'),

    # Caregiver Management Views
    path('caregiver/', views.caregiver_overview_view, name='caregiver_overview'),
    path('caregiver/<int:patient_id>/', views.caregiver_overview_view, name='caregiver_overview_patient'),
    
    # People I Know CRUD
    path('caregiver/<int:patient_id>/person/add/', views.person_create_view, name='person_create'),
    path('caregiver/person/<int:person_id>/edit/', views.person_edit_view, name='person_edit'),
    path('caregiver/person/<int:person_id>/delete/', views.person_delete_view, name='person_delete'),

    # Life Stories CRUD
    path('caregiver/<int:patient_id>/story/add/', views.memory_create_view, name='memory_create'),
    path('caregiver/story/<int:memory_id>/edit/', views.memory_edit_view, name='memory_edit'),
    path('caregiver/story/<int:memory_id>/delete/', views.memory_delete_view, name='memory_delete'),
]
