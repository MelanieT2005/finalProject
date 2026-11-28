from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/<str:username>/', views.profile_view, name='profile'),
    path('profile/<str:username>/edit/', views.edit_profile, name='edit_profile'),
    path('search/', views.search_albums, name='search_albums'),
    path('albums/add/<int:collection_id>/', views.add_album, name='add_album'),
    path('albums/<int:album_id>/', views.album_detail, name='album_detail'),
]
