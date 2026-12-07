from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import login, logout
from django.views.decorators.http import require_POST
from .models import Album, Profile, Follow, AlbumLike, Review, TopAlbum
import requests
import re


def home(request):

    recent_reviews =[]

    if request.user.is_authenticated:

        # get users current user follows
        following_users = Follow.objects.filter(
            follower=request.user
        ).values_list('following', flat=True)

        # get recent reviews by those users
        recent_reviews = Review.objects.filter(
            user__in=following_users
        ).select_related(
            'user', 'album'
        ).order_by('-created_at')[:5]

    return render(request, 'finalProjectApp/home.html',{
        'recent_reviews': recent_reviews,
        
        })


def profile_view(request, username):
    user = get_object_or_404(User, username=username)
    profile, created = Profile.objects.get_or_create(user=user)

    followers_count = Follow.objects.filter(following=user).count()
    following_count = Follow.objects.filter(follower=user).count()

    is_following = False

    if request.user.is_authenticated:
        is_following = Follow.objects.filter(
            follower=request.user,
            following=user
        ).exists()

    liked_albums = Album.objects.filter(
        likes__user=user
    )
    # user reviews
    user_reviews = Review.objects.filter(
        user=user
    ).order_by('-created_at')

    # user top albums
    top_albums = TopAlbum.objects.filter(
        user=user
    ).select_related('album').order_by('created_at')


    return render(request, 'finalProjectApp/profile.html', {
        'profile': profile,
        'followers_count': followers_count,
        'following_count': following_count,
        'is_following': is_following,
        'liked_albums': liked_albums,
        'user_reviews': user_reviews,
        'top_albums': top_albums,
    })


@login_required(login_url='login')
@require_POST
def follow_user(request, username):
    user = get_object_or_404(User, username=username)

    if request.user != user:
        Follow.objects.get_or_create(
            follower=request.user,
            following=user
        )

    return redirect('profile', username=username)


@login_required(login_url='login')
@require_POST
def unfollow_user(request, username):
    user = get_object_or_404(User, username=username)

    Follow.objects.filter(
        follower=request.user,
        following=user
    ).delete()

    return redirect('profile', username=username)


@login_required(login_url='login')
def following_list(request, username):
    user = get_object_or_404(User, username=username)

    following = Follow.objects.filter(
        follower=user
    ).select_related('following')

    following_users = [follow.following for follow in following]

    return render(request, 'finalProjectApp/following.html', {
        'profile_user': user,
        'following_users': following_users,
    })


@login_required
def edit_profile(request, username):
    user = get_object_or_404(User, username=username)

    if request.user != user:
        raise PermissionDenied

    profile, created = Profile.objects.get_or_create(user=user)

    if request.method == 'POST':
        profile.bio = request.POST.get('bio', '')

        if request.POST.get('remove_picture') == 'on':
            profile.profile_picture.delete(save=False)
            profile.profile_picture = None

        elif 'profile_picture' in request.FILES:
            profile.profile_picture = request.FILES['profile_picture']

        profile.save()

        return redirect('profile', username=username)

    return render(request, 'finalProjectApp/edit_profile.html', {'profile': profile})


def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')

    else:
        form = UserCreationForm()

    return render(request, 'register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('home')

    else:
        form = AuthenticationForm()

    return render(request, 'login.html', {'form': form})


def logout_view(request):
    if request.method == 'POST':
        logout(request)

    return redirect('login')


def search_users(request):
    query = request.GET.get('q', '').strip()

    users = User.objects.filter(
        username__icontains=query
    ).order_by('username') if query else User.objects.none()

    return render(request, 'finalProjectApp/people.html', {
        'users': users,
        'query': query,
    })


def search_albums(request):
    query = request.GET.get('q', '') or request.GET.get('artist', '')
    search_type = request.GET.get('search_type', 'artist')

    albums = []

    # Artist search
    if search_type == 'artist' and query:
        url = 'https://itunes.apple.com/search'
        parameters = {
            'term': query,
            'entity': 'musicArtist',
            'limit': 10
        }

        response = requests.get(url, params=parameters)

        if response.status_code == 200:
            data = response.json()
            artists = data.get('results', [])

            if artists:
                artist_id = artists[0].get('artistId')

                url = 'https://itunes.apple.com/lookup'
                parameters = {
                    'id': artist_id,
                    'entity': 'album',
                    'limit': 200
                }

                response = requests.get(url, params=parameters)

                if response.status_code == 200:
                    data = response.json()
                    results = data.get('results', [])

                    albums = [
                        album for album in results
                        if album.get('wrapperType') == 'collection'
                    ]

                    albums.sort(key=lambda album: album.get('releaseDate', ''))

    # Album search
    elif search_type == 'album':

        if query and not request.GET.get('artist'):
            return render(request, 'finalProjectApp/search_results.html', {
                'albums': [],
                'query': query,
                'search_type': search_type
            })

        album_title = request.GET.get('album_title', query)
        artist_name = request.GET.get('artist', '')

        if album_title and artist_name:
            url = 'https://itunes.apple.com/search'
            parameters = {
                'term': artist_name,
                'entity': 'musicArtist',
                'limit': 10
            }

            response = requests.get(url, params=parameters)

            if response.status_code == 200:
                data = response.json()
                artists = data.get('results', [])

                for artist in artists:
                    artist_id = artist.get('artistId')

                    if not artist_id:
                        continue

                    url = 'https://itunes.apple.com/lookup'
                    parameters = {
                        'id': artist_id,
                        'entity': 'album',
                        'limit': 200
                    }

                    response = requests.get(url, params=parameters)

                    if response.status_code == 200:
                        data = response.json()
                        results = data.get('results', [])

                        artist_albums = [
                            album for album in results
                            if album.get('wrapperType') == 'collection'
                        ]

                        query_words = re.findall(r'\b\w+\b', album_title.lower())

                        matching_albums = []

                        for album in artist_albums:
                            title = album.get('collectionName', '').lower()
                            title_words = re.findall(r'\b\w+\b', title)

                            if all(word in title_words for word in query_words):
                                matching_albums.append(album)

                        albums.extend(matching_albums)

    # Album artwork
    for album in albums:
        artwork = album.get('artworkUrl600') or album.get('artworkUrl100') or ''

        album['artworkUrl'] = artwork.replace(
            '100x100bb', '600x600bb'
        ).replace('100x100', '600x600')

    return render(request, 'finalProjectApp/search_results.html', {
        'albums': albums,
        'query': query,
        'search_type': search_type,
        'album_title': request.GET.get('album_title', query),
        'artist_name': request.GET.get('artist', '')
    })


def add_album(request, collection_id):
    if request.method != 'POST':
        return redirect('home')

    album = Album.objects.filter(collection_id=collection_id).first()

    if album:
        return redirect('album_detail', album_id=album.id)

    url = 'https://itunes.apple.com/lookup'
    parameters = {
        'id': collection_id
    }

    response = requests.get(url, params=parameters)

    if response.status_code == 200:
        data = response.json()
        results = data.get('results', [])

        if results:
            album_data = results[0]

            album = Album.objects.create(
                title=album_data.get('collectionName'),
                artist=album_data.get('artistName'),
                cover_image=album_data.get('artworkUrl100', '').replace('100x100bb', '600x600bb'),
                release_date=album_data.get('releaseDate', '')[:10] or None,
                genre=album_data.get('primaryGenreName', ''),
                collection_id=collection_id
            )

            return redirect('album_detail', album_id=album.id)

    return redirect('search_albums')


def album_detail(request, album_id):
    album = get_object_or_404(Album, id=album_id)

    # retrieve reviews for this album
    reviews = Review.objects.filter(
        album=album
    ).order_by('-created_at')

    is_liked = False
    user_review= None
    is_top_album = False
    top_album_count = 0

    if request.user.is_authenticated:
        is_liked = AlbumLike.objects.filter(
            user=request.user,
            album=album
        ).exists()

        user_review= Review.objects.filter(
            user=request.user,
            album=album
               
        ).first()

        is_top_album = TopAlbum.objects.filter(
            user= request.user,
            album= album
            
        ).exists()

        top_album_count = TopAlbum.objects.filter(
            user=request.user
        ).count()



    return render(request, 'finalProjectApp/album_detail.html', {
        'album': album,
        'is_liked': is_liked,
        'reviews': reviews,
        'user_review': user_review,
        'is_top_album': is_top_album,
        'top_album_count': top_album_count,
    })

# create reviews
@login_required(login_url='login')
@require_POST
def create_review(request, album_id):
    album= get_object_or_404(Album, id=album_id)

    rating = request.POST.get('rating')
    review_text = request.POST.get('review_text')

    if Review.objects.filter(user=request.user, album=album).exists():
        return redirect('album_detail', album_id=album.id)

    # validation
    try:
        rating= int(rating)
    except (ValueError,TypeError):
        return redirect('album_detail', album_id=album.id)

    if rating not in range (1,6):
        return redirect('album_detail', album_id=album.id)

    if not review_text.strip():
        return redirect('album_detail', album_id=album.id)

    Review.objects.create(
        user= request.user,
        album= album,
        rating= rating,
        review_text= review_text
    )

    return redirect('album_detail', album_id=album.id)

# edit reviews
@login_required(login_url='login')
def edit_review(request, review_id):

    review= get_object_or_404(
        
        Review,
        id= review_id,
        user= request.user

        )

    if request.method == 'POST':

        rating= request.POST.get('rating')
        review_text = request.POST.get('review_text', '').strip()

        # validate rating
        try:
            rating= int(rating)
        except (ValueError,TypeError):
            rating = None

        if rating not in range(1,6):
            error = "Please select a valid rating."
        elif not review_text:
            error = "Please enter a written review."
        else:
            review.rating = rating
            review.review_text = review_text
            review.save()

            return redirect('album_detail', album_id=review.album.id)
        
        return render(request, 'finalProjectApp/edit_review.html',{
            
            'review': review,
            'error': error,
            'rating_value': request.POST.get('rating',''),
            'review_text_value': request.POST.get('review_text',''),

            })

    return render(request, 'finalProjectApp/edit_review.html', {
        
        'review': review,
        'rating_value': review.rating,
        'review_text_value': review.review_text,
        
        })

# delete reviews
@login_required(login_url='login')
@require_POST
def delete_review(request, review_id):

    review= get_object_or_404(
        
        Review,
        id= review_id,
        user= request.user
        
        )

    album_id= review.album.id

    review.delete()

    return redirect('album_detail', album_id=album_id)


@login_required(login_url='login')
@require_POST
def like_album(request, album_id):
    album = get_object_or_404(Album, id=album_id)

    AlbumLike.objects.get_or_create(
        user=request.user,
        album=album
    )

    return redirect('album_detail', album_id=album.id)


@login_required(login_url='login')
@require_POST
def unlike_album(request, album_id):
    album = get_object_or_404(Album, id=album_id)

    AlbumLike.objects.filter(
        user=request.user,
        album=album
    ).delete()

    return redirect('album_detail', album_id=album.id)

# add to top albums
@login_required(login_url='login')
@require_POST
def add_top_album(request, album_id):
    album= get_object_or_404(Album, id=album_id)

    already_added= TopAlbum.objects.filter(
        user=request.user,
        album=album
        ).exists()

    if not already_added:
        top_album_count = TopAlbum.objects.filter(
            user=request.user
            ).count()

    # allow up to 4
    if top_album_count < 4:
        TopAlbum.objects.create(
            user=request.user,
            album=album
            )

    return redirect('album_detail', album_id=album.id)

# remove from top albums
@login_required(login_url='login')
@require_POST
def remove_top_album(request, album_id):
    album= get_object_or_404(Album, id=album_id)

    TopAlbum.objects.filter(
        user= request.user,
        album= album 
        ).delete()

    return redirect('album_detail', album_id=album.id)