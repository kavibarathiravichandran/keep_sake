from django.contrib.auth.models import User
from django.db import models
from django.db.models import F, Q


STUDIO_PALETTE = [
    '#c2410c',
    '#b45309',
    '#3f6212',
    '#0f766e',
    '#1d4ed8',
    '#be185d',
    '#7c3aed',
    '#334155',
]

CARD_STYLES = [
    ('polaroid', 'Polaroid Frame'),
    ('note', 'Sticky Note'),
    ('editorial', 'Gallery Editorial'),
    ('ticket', 'Vintage Stub'),
]

PAPER_TINTS = [
    ('cream', 'Warm Cream'),
    ('butter', 'Sunlit Butter'),
    ('sage', 'Soft Sage'),
    ('blush', 'Rose Blush'),
    ('sky', 'Morning Sky'),
    ('midnight', 'Midnight Ink'),
]

MOOD_TAGS = [
    ('daily', '#daily'),
    ('travel', '#travel'),
    ('coding', '#coding'),
    ('coffee', '#coffee'),
    ('music', '#music'),
    ('art', '#art'),
    ('books', '#books'),
]


class StudioProfile(models.Model):
    """User's personal exhibition studio profile."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='studio')
    display_name = models.CharField(max_length=80, blank=True)
    studio_title = models.CharField(max_length=100, blank=True, default='Visual Journal')
    bio = models.TextField(max_length=280, blank=True)
    favorite_mood = models.CharField(max_length=20, choices=MOOD_TAGS, default='daily')
    location = models.CharField(max_length=80, blank=True)
    avatar_color = models.CharField(max_length=7, default='#c2410c')
    avatar_image = models.FileField(upload_to='avatars/', blank=True, null=True)
    pinned_post = models.ForeignKey(
        'KeepsakePost',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pinned_on_studios',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'@{self.user.username} Studio'

    @property
    def name(self):
        return self.display_name.strip() or self.user.get_full_name().strip() or self.user.username

    @property
    def initials(self):
        parts = self.name.split()
        if len(parts) >= 2:
            return (parts[0][0] + parts[1][0]).upper()
        return self.name[:2].upper()

    @property
    def followers_count(self):
        return self.user.studio_followers.count()

    @property
    def following_count(self):
        return self.user.studio_following.count()

    @property
    def keepsakes_count(self):
        return self.user.keepsakes.count()


class CircleFollow(models.Model):
    """Directed follow relationship between studio creators."""

    follower = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='studio_following',
    )
    following = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='studio_followers',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['follower', 'following'], name='unique_circle_follow'),
            models.CheckConstraint(
                condition=~Q(follower=F('following')),
                name='prevent_self_circle_follow',
            ),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f'@{self.follower.username} -> @{self.following.username}'


class KeepsakePost(models.Model):
    """Styled scrapbook card posted onto the Keepsake wall."""

    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='keepsakes')
    title = models.CharField(max_length=120, blank=True)
    caption = models.TextField(max_length=1000)
    card_style = models.CharField(max_length=20, choices=CARD_STYLES, default='polaroid')
    paper_tint = models.CharField(max_length=20, choices=PAPER_TINTS, default='cream')
    mood_tag = models.CharField(max_length=20, choices=MOOD_TAGS, default='daily')
    image = models.FileField(upload_to='keepsakes/', blank=True, null=True)
    image_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        label = self.title or self.caption[:40]
        return f'@{self.author.username} [{self.card_style}]: {label}'

    @property
    def media_src(self):
        if self.image:
            return self.image.url
        return self.image_url

    @property
    def likes_count(self):
        return self.likes.count()

    @property
    def notes_count(self):
        return self.notes.count()


class KeepsakeLike(models.Model):
    """Heart / spark reaction on a keepsake card."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='keepsake_likes')
    post = models.ForeignKey(KeepsakePost, on_delete=models.CASCADE, related_name='likes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'post'], name='unique_keepsake_like'),
        ]
        ordering = ['-created_at']


class KeepsakeNote(models.Model):
    """Comment note attached to a keepsake card."""

    post = models.ForeignKey(KeepsakePost, on_delete=models.CASCADE, related_name='notes')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='keepsake_notes')
    content = models.TextField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f'Note by @{self.author.username} on Keepsake #{self.post_id}'
