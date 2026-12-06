from django.urls import path
from . import views

app_name = 'games'

urlpatterns = [
    # Patient UI
    path('', views.games_list_view, name='list'),
    path('memory-match/', views.memory_match_direct_view, name='memory_match'),
    path('who-is-this/', views.who_is_this_play_view, name='who_is_this'),
    path('word-object-recall/', views.word_object_recall_view, name='word_object_recall'),
    path('daily-orientation/', views.daily_orientation_view, name='daily_orientation'),
    path('pattern-recognition/', views.pattern_recognition_view, name='pattern_recognition'),
    path('<slug:slug>/instructions/', views.game_instructions_view, name='instructions'),
    path('<slug:slug>/play/', views.game_launch_view, name='play'),
    path('sessions/<int:session_id>/summary/', views.session_summary_view, name='session_summary'),

    # Secure Result API
    path('api/save-session/', views.api_save_session_view, name='api_save_session'),
]
