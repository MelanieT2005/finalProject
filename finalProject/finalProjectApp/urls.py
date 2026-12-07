from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Profiles
    path('profile/<str:username>/', views.profile_view, name='profile'),
    path('profile/<str:username>/edit/', views.edit_profile, name='edit_profile'),
    path('profile/<str:username>/follow/', views.follow_user, name='follow_user'),
    path('profile/<str:username>/unfollow/', views.unfollow_user, name='unfollow_user'),
    path('profile/<str:username>/following/', views.following_list, name='following_list'),

    path('people/', views.search_users, name='search_users'),

    # Album search and details
    path('search/', views.search_albums, name='search_albums'),
    path('albums/add/<int:collection_id>/', views.add_album, name='add_album'),
    path('albums/<int:album_id>/', views.album_detail, name='album_detail'),

    # Album likes
    path('albums/<int:album_id>/like/', views.like_album, name='like_album'),
    path('albums/<int:album_id>/unlike/', views.unlike_album, name='unlike_album'),

    # Album reviews
    path('albums/<int:album_id>/review/', views.create_review, name='create_review'),
    path('reviews/<int:review_id>/edit/', views.edit_review, name='edit_review'),
    path('reviews/<int:review_id>/delete/', views.delete_review, name='delete_review'),

    #Top albums
    path('albums/<int:album_id>/add-to-top/', views.add_top_album, name='add_top_album'),
    path('albums/<int:album_id>/remove-from-top', views.remove_top_album, name='remove_top_album'),
]