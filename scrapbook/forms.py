from pathlib import Path

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from .models import (
    CARD_STYLES,
    MOOD_TAGS,
    PAPER_TINTS,
    STUDIO_PALETTE,
    KeepsakeNote,
    KeepsakePost,
    StudioProfile,
)

ALLOWED_IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.webp', '.gif'}
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024


def validate_image_file(uploaded_file):
    if not uploaded_file:
        return uploaded_file
    ext = Path(uploaded_file.name).suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError('Please upload a PNG, JPG, WEBP, or GIF image.')
    if uploaded_file.size > MAX_IMAGE_SIZE_BYTES:
        raise ValidationError('Image must be 5 MB or smaller.')
    return uploaded_file


class RegisterForm(UserCreationForm):
    display_name = forms.CharField(max_length=80, required=False, label='Display name')
    studio_title = forms.CharField(max_length=100, required=False, label='Studio title')
    email = forms.EmailField(required=True, label='Email address')

    class Meta:
        model = User
        fields = ('username', 'display_name', 'studio_title', 'email')

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError('An account with this email already exists.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            studio = user.studio
            display_name = self.cleaned_data.get('display_name', '').strip()
            studio_title = self.cleaned_data.get('studio_title', '').strip()
            if display_name:
                studio.display_name = display_name
            if studio_title:
                studio.studio_title = studio_title
            studio.save()
        return user


class LoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={'autocomplete': 'username'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}))


class StudioProfileForm(forms.ModelForm):
    avatar_color = forms.ChoiceField(
        choices=[(c, c) for c in STUDIO_PALETTE],
        widget=forms.RadioSelect,
    )

    class Meta:
        model = StudioProfile
        fields = (
            'display_name',
            'studio_title',
            'bio',
            'favorite_mood',
            'location',
            'avatar_color',
            'avatar_image',
        )

    def clean_avatar_image(self):
        return validate_image_file(self.cleaned_data.get('avatar_image'))


class KeepsakePostForm(forms.ModelForm):
    card_style = forms.ChoiceField(choices=CARD_STYLES, initial='polaroid')
    paper_tint = forms.ChoiceField(choices=PAPER_TINTS, initial='cream')
    mood_tag = forms.ChoiceField(choices=MOOD_TAGS, initial='daily')

    class Meta:
        model = KeepsakePost
        fields = ('title', 'caption', 'card_style', 'paper_tint', 'mood_tag', 'image', 'image_url')

    def clean_caption(self):
        caption = self.cleaned_data.get('caption', '').strip()
        if not caption:
            raise ValidationError('Caption cannot be empty.')
        return caption

    def clean_image(self):
        return validate_image_file(self.cleaned_data.get('image'))


class KeepsakeNoteForm(forms.ModelForm):
    class Meta:
        model = KeepsakeNote
        fields = ('content',)

    def clean_content(self):
        content = self.cleaned_data.get('content', '').strip()
        if not content:
            raise ValidationError('Note cannot be empty.')
        return content
