from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import login, logout
from django.views.decorators.http import require_POST
from .models import Profile, Follow


def home(request):
    return render(request, 'finalProjectApp/home.html')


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

    return render(request, 'finalProjectApp/profile.html', {
        'profile': profile,
        'followers_count': followers_count,
        'following_count': following_count,
        'is_following': is_following,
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
