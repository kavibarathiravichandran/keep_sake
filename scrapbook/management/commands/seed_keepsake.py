from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from scrapbook.models import CircleFollow, KeepsakeLike, KeepsakeNote, KeepsakePost


class Command(BaseCommand):
    help = 'Seed Keepsake with sample studio profiles, styled cards, notes, likes, and circle follows.'

    def handle(self, *args, **options):
        creators = [
            {
                'username': 'claire',
                'email': 'claire@example.com',
                'display_name': 'Claire Moreau',
                'studio_title': '35mm & Morning Coffee',
                'bio': 'Collecting small analog moments, rainy bookshop finds, and handwritten notes.',
                'favorite_mood': 'coffee',
                'location': 'Portland, OR',
                'avatar_color': '#c2410c',
            },
            {
                'username': 'devon',
                'email': 'devon@example.com',
                'display_name': 'Devon Brooks',
                'studio_title': 'Midnight Code & Vinyl',
                'bio': 'Building indie tools after dusk. Jazz records, terminal themes, and weekend hikes.',
                'favorite_mood': 'coding',
                'location': 'Chicago, IL',
                'avatar_color': '#1d4ed8',
            },
            {
                'username': 'hana',
                'email': 'hana@example.com',
                'display_name': 'Hana Takahashi',
                'studio_title': 'Paper & Botanicals',
                'bio': 'Watercolor sketches, ceramic mugs, and slow Sunday journals.',
                'favorite_mood': 'art',
                'location': 'Kyoto, Japan',
                'avatar_color': '#3f6212',
            },
            {
                'username': 'samir',
                'email': 'samir@example.com',
                'display_name': 'Samir Rao',
                'studio_title': 'City Trains & Paperbacks',
                'bio': 'Documenting transit architecture and favorite paragraphs from sci-fi novels.',
                'favorite_mood': 'books',
                'location': 'Mumbai, India',
                'avatar_color': '#be185d',
            },
        ]

        users = {}
        for info in creators:
            user, created = User.objects.get_or_create(
                username=info['username'],
                defaults={'email': info['email']},
            )
            if created:
                user.set_password('demo12345')
                user.save()
            studio = user.studio
            studio.display_name = info['display_name']
            studio.studio_title = info['studio_title']
            studio.bio = info['bio']
            studio.favorite_mood = info['favorite_mood']
            studio.location = info['location']
            studio.avatar_color = info['avatar_color']
            studio.save()
            users[info['username']] = user

        if KeepsakePost.objects.exists():
            self.stdout.write(self.style.WARNING('Keepsakes already exist; skipping duplicate seed.'))
            return

        posts_data = [
            {
                'author': 'claire',
                'title': 'Pour-over before the city wakes up',
                'caption': 'Rain tapping on the window, fresh Ethiopian roast, and twenty quiet minutes with a fountain pen before opening my laptop.',
                'card_style': 'polaroid',
                'paper_tint': 'cream',
                'mood_tag': 'coffee',
            },
            {
                'author': 'devon',
                'title': 'Midnight refactor log #14',
                'caption': 'Replaced three tangled callbacks with one clean state machine. Nothing beats the calm of a quiet terminal at 1:15 AM.',
                'card_style': 'editorial',
                'paper_tint': 'midnight',
                'mood_tag': 'coding',
            },
            {
                'author': 'hana',
                'title': 'Moss & Ceramic Palette',
                'caption': 'Testing olive-sage pigment blends on cold-pressed cotton paper today. Imperfect edges always feel more alive.',
                'card_style': 'note',
                'paper_tint': 'sage',
                'mood_tag': 'art',
            },
            {
                'author': 'samir',
                'title': 'Platform 4, 06:40 Express',
                'caption': 'Kept the ticket stub from an unplanned coastal train trip. Reading chapter six while watching the ocean mist roll in.',
                'card_style': 'ticket',
                'paper_tint': 'butter',
                'mood_tag': 'travel',
            },
            {
                'author': 'claire',
                'title': 'A paragraph worth pinning',
                'caption': '"How we spend our days is, of course, how we spend our lives." — Annie Dillard.',
                'card_style': 'note',
                'paper_tint': 'blush',
                'mood_tag': 'books',
            },
            {
                'author': 'devon',
                'title': 'Lo-fi tape loop on repeat',
                'caption': 'Found a dusty cassette from 2019 with acoustic guitar chords recorded on a single mic. Warm hiss and zero perfection.',
                'card_style': 'ticket',
                'paper_tint': 'sky',
                'mood_tag': 'music',
            },
        ]

        created = []
        for item in posts_data:
            p = KeepsakePost.objects.create(
                author=users[item['author']],
                title=item['title'],
                caption=item['caption'],
                card_style=item['card_style'],
                paper_tint=item['paper_tint'],
                mood_tag=item['mood_tag'],
            )
            created.append(p)

        # Pin Claire's first keepsake on her studio
        claire_studio = users['claire'].studio
        claire_studio.pinned_post = created[0]
        claire_studio.save(update_fields=['pinned_post'])

        # Notes
        KeepsakeNote.objects.create(
            post=created[0],
            author=users['hana'],
            content='This whole mood feels so peaceful. Which fountain pen ink do you use?',
        )
        KeepsakeNote.objects.create(
            post=created[1],
            author=users['claire'],
            content='The midnight editorial card suits this perfectly!',
        )
        KeepsakeNote.objects.create(
            post=created[2],
            author=users['samir'],
            content='Love that sage paper tint.',
        )

        # Circle follows
        for f, t in [
            ('claire', 'hana'),
            ('claire', 'devon'),
            ('devon', 'claire'),
            ('hana', 'claire'),
            ('hana', 'samir'),
            ('samir', 'claire'),
        ]:
            CircleFollow.objects.get_or_create(follower=users[f], following=users[t])

        # Likes
        for u, p in [
            ('hana', created[0]),
            ('devon', created[0]),
            ('samir', created[0]),
            ('claire', created[1]),
            ('hana', created[1]),
            ('claire', created[2]),
            ('devon', created[3]),
            ('claire', created[4]),
        ]:
            KeepsakeLike.objects.get_or_create(user=users[u], post=p)

        self.stdout.write(self.style.SUCCESS('Keepsake seeded! Demo login: claire / demo12345'))
