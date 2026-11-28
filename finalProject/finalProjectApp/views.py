from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import login, logout
from .models import Album, Profile
import requests
import re


def home(request):
    return render(request, 'finalProjectApp/home.html')


def profile_view(request, username):
    user = get_object_or_404(User, username=username)
    profile, created = Profile.objects.get_or_create(user=user)

    return render(request, 'finalProjectApp/profile.html', {'profile': profile})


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

        # If coming from the home page, just open the search page
        if query and not request.GET.get('artist'):
            return render(request, 'finalProjectApp/search_results.html', {
                'albums': [],
                'query': query,
                'search_type': search_type
            })

        # If both album title and artist are provided, search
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

    # album artwork 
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

    # Check if the album already exists
    album = Album.objects.filter(collection_id=collection_id).first()

    if album:
        return redirect('album_detail', album_id=album.id)

    # Get album information from iTunes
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

            # Save album to database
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

    return render(request, 'finalProjectApp/album_detail.html', {
        'album': album
    })
