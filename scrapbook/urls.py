from django.urls import path

from . import views

urlpatterns = [
    path('', views.wall_view, name='wall'),
    path('creators/', views.creators_view, name='creators'),
    path('keepsake/<int:post_id>/', views.keepsake_detail_view, name='keepsake_detail'),
    path('studio/settings/', views.edit_studio_view, name='edit_studio'),
    path('studio/<str:username>/', views.studio_view, name='studio'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    # JSON APIs
    path('api/keepsakes/create/', views.api_create_keepsake, name='api_create_keepsake'),
    path('api/keepsakes/<int:post_id>/edit/', views.api_edit_keepsake, name='api_edit_keepsake'),
    path('api/keepsakes/<int:post_id>/delete/', views.api_delete_keepsake, name='api_delete_keepsake'),
    path('api/keepsakes/<int:post_id>/like/', views.api_toggle_like, name='api_toggle_like'),
    path('api/keepsakes/<int:post_id>/pin/', views.api_toggle_pin, name='api_toggle_pin'),
    path('api/keepsakes/<int:post_id>/notes/', views.api_add_note, name='api_add_note'),
    path('api/notes/<int:note_id>/delete/', views.api_delete_note, name='api_delete_note'),
    path('api/studios/<str:username>/follow/', views.api_toggle_follow, name='api_toggle_follow'),
    path('api/studios/<str:username>/connections/', views.api_studio_connections, name='api_studio_connections'),
]
