from django.db import models
from django.contrib.auth.models import User
from django.db.models import constraints


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    bio = models.TextField(blank=True)
    profile_picture = models.ImageField(upload_to='profile_pictures/', blank=True, null=True)

    def __str__(self):
        return self.user.username


class Follow(models.Model):
    follower = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='following'
    )
    following = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='followers'
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['follower', 'following'],
                name='unique_followers'
            ),
            models.CheckConstraint(
                check=~models.Q(follower=models.F('following')),
                name='no_self_follow'
            )
        ]

    def __str__(self):
        return f"{self.follower.username} follows {self.following.username}"


class Album(models.Model):
    title = models.CharField(max_length=200)
    artist = models.CharField(max_length=200)
    cover_image = models.URLField(blank=True)
    release_date = models.DateField(null=True, blank=True)
    genre = models.CharField(max_length=100, blank=True)
    collection_id = models.BigIntegerField(unique=True)

    def __str__(self):
        return self.title


class AlbumLike(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='album_likes'
    )
    album = models.ForeignKey(
        Album,
        on_delete=models.CASCADE,
        related_name='likes'
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'album'],
                name='unique_album_like'
            )
        ]

    def __str__(self):
        return f"{self.user.username} likes {self.album.title}"

# Reviews and Top Albumns

class Review(models.Model):
    review_text = models.TextField()
    rating = models.PositiveSmallIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='reviews'
    )
    album = models.ForeignKey(
        Album,
        on_delete=models.CASCADE,
        related_name='reviews'
    )

    class Meta:
        constraints=[
            models.UniqueConstraint(
                fields=['user','album'],
                name='unique_album_review'
            ),
            models.CheckConstraint(
                check=models.Q(rating__gte=1, rating__lte=5),
                name='rating_between_1_and_5'
            )
            
        ]

    def __str__(self):
        return f"{self.user.username} reviewed {self.album.title}"

class TopAlbum(models.Model):
    user= models.ForeignKey(
        User,
        on_delete= models.CASCADE,
        related_name='top_albums'
        )

    album=models.ForeignKey(
        Album,
        on_delete=models.CASCADE,
        related_name='favorited_by'
        )

    created_at= models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints=[
            models.UniqueConstraint(
                fields=['user','album'],
                name='unique_top_album'
                )
            ]

    # might have to change this
    def __str__(self):
        return f"{self.user.username}'s favorite album: {self.album.title}"