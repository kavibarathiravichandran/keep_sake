from django.contrib import admin

from .models import CircleFollow, KeepsakeLike, KeepsakeNote, KeepsakePost, StudioProfile


@admin.register(StudioProfile)
class StudioProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'display_name', 'studio_title', 'favorite_mood', 'created_at')
    search_fields = ('user__username', 'display_name', 'studio_title', 'bio')


@admin.register(KeepsakePost)
class KeepsakePostAdmin(admin.ModelAdmin):
    list_display = ('id', 'author', 'title', 'card_style', 'paper_tint', 'mood_tag', 'created_at')
    list_filter = ('card_style', 'paper_tint', 'mood_tag')
    search_fields = ('author__username', 'title', 'caption')


@admin.register(KeepsakeNote)
class KeepsakeNoteAdmin(admin.ModelAdmin):
    list_display = ('id', 'post', 'author', 'content', 'created_at')


@admin.register(KeepsakeLike)
class KeepsakeLikeAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'post', 'created_at')


@admin.register(CircleFollow)
class CircleFollowAdmin(admin.ModelAdmin):
    list_display = ('id', 'follower', 'following', 'created_at')
