import json

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count, Exists, OuterRef, Prefetch, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timesince import timesince
from django.views.decorators.http import require_GET, require_POST

from .forms import KeepsakeNoteForm, KeepsakePostForm, LoginForm, RegisterForm, StudioProfileForm
from .models import (
    CARD_STYLES,
    MOOD_TAGS,
    PAPER_TINTS,
    CircleFollow,
    KeepsakeLike,
    KeepsakeNote,
    KeepsakePost,
    StudioProfile,
)


def _annotate_keepsakes(queryset, viewer):
    """Attach prefetched notes, reaction counts, and viewer like state."""
    notes_qs = KeepsakeNote.objects.select_related('author', 'author__studio').order_by('created_at')
    qs = queryset.select_related('author', 'author__studio').prefetch_related(
        Prefetch('notes', queryset=notes_qs),
    ).annotate(
        like_total=Count('likes', distinct=True),
        note_total=Count('notes', distinct=True),
    )
    if viewer.is_authenticated:
        qs = qs.annotate(
            viewer_liked=Exists(KeepsakeLike.objects.filter(post=OuterRef('pk'), user=viewer))
        )
    return qs


def _serialize_studio_user(user_obj, viewer=None):
    studio, _ = StudioProfile.objects.get_or_create(user=user_obj)
    is_following = False
    if viewer and viewer.is_authenticated and viewer.id != user_obj.id:
        is_following = CircleFollow.objects.filter(follower=viewer, following=user_obj).exists()
    return {
        'id': user_obj.id,
        'username': user_obj.username,
        'name': studio.name,
        'studio_title': studio.studio_title,
        'initials': studio.initials,
        'avatar_color': studio.avatar_color,
        'avatar_url': studio.avatar_image.url if studio.avatar_image else '',
        'studio_url': f'/studio/{user_obj.username}/',
        'is_following': is_following,
        'is_self': bool(viewer and viewer.is_authenticated and viewer.id == user_obj.id),
    }


def _serialize_note(note, viewer=None):
    can_delete = bool(
        viewer
        and viewer.is_authenticated
        and (viewer.id == note.author_id or viewer.id == note.post.author_id)
    )
    return {
        'id': note.id,
        'content': note.content,
        'created_at': f'{timesince(note.created_at)} ago',
        'author': _serialize_studio_user(note.author, viewer=viewer),
        'can_delete': can_delete,
    }


def _serialize_keepsake(post, viewer=None):
    liked = False
    pinned = False
    if viewer and viewer.is_authenticated:
        liked = KeepsakeLike.objects.filter(post=post, user=viewer).exists()
        pinned = bool(viewer.studio.pinned_post_id == post.id)
    return {
        'id': post.id,
        'title': post.title,
        'caption': post.caption,
        'card_style': post.card_style,
        'card_style_label': post.get_card_style_display(),
        'paper_tint': post.paper_tint,
        'mood_tag': post.mood_tag,
        'media_src': post.media_src,
        'created_at': f'{timesince(post.created_at)} ago',
        'author': _serialize_studio_user(post.author, viewer=viewer),
        'likes_count': post.likes.count(),
        'notes_count': post.notes.count(),
        'liked': liked,
        'pinned': pinned,
        'can_edit': bool(viewer and viewer.is_authenticated and viewer.id == post.author_id),
        'detail_url': f'/keepsake/{post.id}/',
    }


def _parse_payload(request):
    if request.content_type and 'application/json' in request.content_type:
        try:
            return json.loads(request.body.decode('utf-8') or '{}')
        except json.JSONDecodeError:
            return {}
    return request.POST


def wall_view(request):
    scope = request.GET.get('scope', 'all')
    style_filter = request.GET.get('style', '').strip()
    mood_filter = request.GET.get('mood', '').strip()
    query = request.GET.get('q', '').strip()

    posts_qs = KeepsakePost.objects.all()
    if scope == 'circle':
        if request.user.is_authenticated:
            following_ids = CircleFollow.objects.filter(follower=request.user).values_list(
                'following_id', flat=True
            )
            posts_qs = posts_qs.filter(Q(author_id__in=following_ids) | Q(author=request.user))
        else:
            scope = 'all'

    if style_filter in dict(CARD_STYLES):
        posts_qs = posts_qs.filter(card_style=style_filter)
    else:
        style_filter = ''

    if mood_filter in dict(MOOD_TAGS):
        posts_qs = posts_qs.filter(mood_tag=mood_filter)
    else:
        mood_filter = ''

    if query:
        posts_qs = posts_qs.filter(
            Q(title__icontains=query)
            | Q(caption__icontains=query)
            | Q(author__username__icontains=query)
            | Q(author__studio__display_name__icontains=query)
        )

    posts = _annotate_keepsakes(posts_qs, request.user)[:60]

    suggested_qs = User.objects.select_related('studio').annotate(
        followers_total=Count('studio_followers', distinct=True)
    )
    if request.user.is_authenticated:
        following_ids = CircleFollow.objects.filter(follower=request.user).values_list(
            'following_id', flat=True
        )
        suggested_qs = suggested_qs.exclude(id=request.user.id).exclude(id__in=following_ids)

    return render(
        request,
        'scrapbook/wall.html',
        {
            'posts': posts,
            'scope': scope,
            'style_filter': style_filter,
            'mood_filter': mood_filter,
            'query': query,
            'card_styles': CARD_STYLES,
            'paper_tints': PAPER_TINTS,
            'mood_tags': MOOD_TAGS,
            'suggested_studios': suggested_qs.order_by('-followers_total')[:4],
        },
    )


def creators_view(request):
    query = request.GET.get('q', '').strip()
    studios_qs = User.objects.select_related('studio').annotate(
        followers_total=Count('studio_followers', distinct=True),
        keepsakes_total=Count('keepsakes', distinct=True),
    )
    if query:
        studios_qs = studios_qs.filter(
            Q(username__icontains=query)
            | Q(studio__display_name__icontains=query)
            | Q(studio__studio_title__icontains=query)
            | Q(studio__bio__icontains=query)
        )

    studios = list(studios_qs.order_by('-followers_total', 'username')[:40])
    following_ids = set()
    if request.user.is_authenticated:
        following_ids = set(
            CircleFollow.objects.filter(follower=request.user).values_list('following_id', flat=True)
        )
    for creator in studios:
        creator.is_followed_by_viewer = creator.id in following_ids

    return render(
        request,
        'scrapbook/creators.html',
        {
            'studios': studios,
            'query': query,
        },
    )


def keepsake_detail_view(request, post_id):
    post_qs = _annotate_keepsakes(KeepsakePost.objects.filter(id=post_id), request.user)
    post = get_object_or_404(post_qs)
    is_following = False
    if request.user.is_authenticated and request.user.id != post.author_id:
        is_following = CircleFollow.objects.filter(
            follower=request.user, following=post.author
        ).exists()
    return render(
        request,
        'scrapbook/detail.html',
        {
            'post': post,
            'is_following': is_following,
        },
    )


def studio_view(request, username):
    studio_user = get_object_or_404(
        User.objects.select_related('studio', 'studio__pinned_post'), username=username
    )
    studio, _ = StudioProfile.objects.get_or_create(user=studio_user)

    tab = request.GET.get('tab', 'scrapbook')
    if tab == 'appreciated':
        liked_ids = KeepsakeLike.objects.filter(user=studio_user).values_list('post_id', flat=True)
        posts_qs = KeepsakePost.objects.filter(id__in=liked_ids)
    else:
        tab = 'scrapbook'
        posts_qs = KeepsakePost.objects.filter(author=studio_user)

    posts = _annotate_keepsakes(posts_qs, request.user)
    pinned_post = None
    if studio.pinned_post_id:
        pinned_post = _annotate_keepsakes(
            KeepsakePost.objects.filter(id=studio.pinned_post_id), request.user
        ).first()

    is_following = False
    if request.user.is_authenticated and request.user.id != studio_user.id:
        is_following = CircleFollow.objects.filter(
            follower=request.user, following=studio_user
        ).exists()

    return render(
        request,
        'scrapbook/studio.html',
        {
            'studio_user': studio_user,
            'studio': studio,
            'pinned_post': pinned_post,
            'posts': posts,
            'active_tab': tab,
            'is_following': is_following,
        },
    )


@login_required
def edit_studio_view(request):
    studio, _ = StudioProfile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = StudioProfileForm(request.POST, request.FILES, instance=studio)
        if form.is_valid():
            if request.POST.get('remove_avatar') == '1' and studio.avatar_image:
                studio.avatar_image.delete(save=False)
                studio.avatar_image = None
            try:
                form.save()
            except OSError:
                messages.error(
                    request,
                    'Direct file upload is unavailable on read-only serverless hosting. Your other changes were not saved.',
                )
                return render(request, 'scrapbook/edit_studio.html', {'form': form, 'studio': studio})
            messages.success(request, 'Studio profile updated.')
            return redirect('studio', username=request.user.username)
    else:
        form = StudioProfileForm(instance=studio)
    return render(request, 'scrapbook/edit_studio.html', {'form': form, 'studio': studio})


def register_view(request):
    if request.user.is_authenticated:
        return redirect('wall')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome to Keepsake, @{user.username}!')
            return redirect('wall')
    else:
        form = RegisterForm()
    return render(request, 'scrapbook/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('wall')
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            next_url = request.POST.get('next') or request.GET.get('next') or 'wall'
            return redirect(next_url)
    else:
        form = LoginForm(request)
    return render(request, 'scrapbook/login.html', {'form': form})


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, 'Signed out of Keepsake.')
    return redirect('wall')


@login_required
@require_POST
def api_create_keepsake(request):
    form = KeepsakePostForm(request.POST, request.FILES)
    if not form.is_valid():
        first_error = next(iter(form.errors.values()))[0]
        return JsonResponse({'error': first_error}, status=400)

    post = form.save(commit=False)
    post.author = request.user
    try:
        post.save()
    except OSError:
        return JsonResponse(
            {
                'error': 'Direct photo upload is not supported on read-only serverless hosting. Please paste an Image URL instead.'
            },
            status=400,
        )
    return JsonResponse({'keepsake': _serialize_keepsake(post, viewer=request.user)}, status=201)


@login_required
@require_POST
def api_edit_keepsake(request, post_id):
    post = get_object_or_404(KeepsakePost, id=post_id, author=request.user)
    data = _parse_payload(request)
    caption = (data.get('caption') or '').strip()
    if not caption:
        return JsonResponse({'error': 'Caption cannot be empty.'}, status=400)
    if len(caption) > 1000:
        return JsonResponse({'error': 'Caption must be 1000 characters or fewer.'}, status=400)
    title = (data.get('title') if 'title' in data else post.title) or ''
    post.title = title.strip()[:120]
    post.caption = caption
    post.save(update_fields=['title', 'caption', 'updated_at'])
    return JsonResponse({'id': post.id, 'title': post.title, 'caption': post.caption})


@login_required
@require_POST
def api_delete_keepsake(request, post_id):
    post = get_object_or_404(KeepsakePost, id=post_id, author=request.user)
    post.delete()
    return JsonResponse({'deleted': True, 'post_id': post_id})


@login_required
@require_POST
def api_toggle_like(request, post_id):
    post = get_object_or_404(KeepsakePost, id=post_id)
    like, created = KeepsakeLike.objects.get_or_create(user=request.user, post=post)
    if not created:
        like.delete()
        liked = False
    else:
        liked = True
    return JsonResponse({'liked': liked, 'likes_count': post.likes.count()})


@login_required
@require_POST
def api_toggle_pin(request, post_id):
    post = get_object_or_404(KeepsakePost, id=post_id, author=request.user)
    studio = request.user.studio
    if studio.pinned_post_id == post.id:
        studio.pinned_post = None
        pinned = False
    else:
        studio.pinned_post = post
        pinned = True
    studio.save(update_fields=['pinned_post'])
    return JsonResponse({'pinned': pinned, 'post_id': post.id})


@login_required
@require_POST
def api_add_note(request, post_id):
    post = get_object_or_404(KeepsakePost, id=post_id)
    data = _parse_payload(request)
    form = KeepsakeNoteForm({'content': data.get('content', '')})
    if not form.is_valid():
        first_error = next(iter(form.errors.values()))[0]
        return JsonResponse({'error': first_error}, status=400)

    note = form.save(commit=False)
    note.post = post
    note.author = request.user
    note.save()
    return JsonResponse(
        {
            'note': _serialize_note(note, viewer=request.user),
            'notes_count': post.notes.count(),
        },
        status=201,
    )


@login_required
@require_POST
def api_delete_note(request, note_id):
    note = get_object_or_404(KeepsakeNote.objects.select_related('post'), id=note_id)
    if request.user.id not in (note.author_id, note.post.author_id):
        return JsonResponse({'error': 'Permission denied.'}, status=403)
    post = note.post
    note.delete()
    return JsonResponse({'deleted': True, 'note_id': note_id, 'notes_count': post.notes.count()})


@login_required
@require_POST
def api_toggle_follow(request, username):
    target_user = get_object_or_404(User, username=username)
    if target_user.id == request.user.id:
        return JsonResponse({'error': 'You cannot follow your own studio.'}, status=400)
    relation, created = CircleFollow.objects.get_or_create(follower=request.user, following=target_user)
    if not created:
        relation.delete()
        following = False
    else:
        following = True
    return JsonResponse(
        {
            'following': following,
            'followers_count': target_user.studio_followers.count(),
            'following_count': target_user.studio_following.count(),
        }
    )


@require_GET
def api_studio_connections(request, username):
    target_user = get_object_or_404(User, username=username)
    followers = [
        _serialize_studio_user(rel.follower, viewer=request.user)
        for rel in target_user.studio_followers.select_related('follower', 'follower__studio')
    ]
    following = [
        _serialize_studio_user(rel.following, viewer=request.user)
        for rel in target_user.studio_following.select_related('following', 'following__studio')
    ]
    return JsonResponse({'followers': followers, 'following': following})
