from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from scrapbook.models import CircleFollow, KeepsakeLike, KeepsakeNote, KeepsakePost


class KeepsakeTests(TestCase):
    def setUp(self):
        self.claire = User.objects.create_user(
            username='claire', email='claire@example.com', password='password123'
        )
        self.devon = User.objects.create_user(
            username='devon', email='devon@example.com', password='password123'
        )

    def test_studio_profile_auto_created(self):
        self.assertEqual(self.claire.studio.name, 'claire')
        res = self.client.get(reverse('studio', args=['claire']))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, '@claire')

    def test_create_edit_pin_and_delete_keepsake(self):
        self.client.login(username='claire', password='password123')
        create_res = self.client.post(
            reverse('api_create_keepsake'),
            {
                'title': 'Rainy Tea',
                'caption': 'Quiet evening sketch.',
                'card_style': 'note',
                'paper_tint': 'sage',
                'mood_tag': 'art',
            },
        )
        self.assertEqual(create_res.status_code, 201)
        post_id = create_res.json()['keepsake']['id']

        # Pin to studio highlight
        pin_res = self.client.post(reverse('api_toggle_pin', args=[post_id]))
        self.assertEqual(pin_res.status_code, 200)
        self.assertTrue(pin_res.json()['pinned'])
        self.claire.studio.refresh_from_db()
        self.assertEqual(self.claire.studio.pinned_post_id, post_id)

        # Devon cannot edit Claire's keepsake
        self.client.login(username='devon', password='password123')
        forbid = self.client.post(
            reverse('api_edit_keepsake', args=[post_id]),
            {'title': 'Hack', 'caption': 'Nope'},
        )
        self.assertEqual(forbid.status_code, 404)

        # Claire edits and deletes
        self.client.login(username='claire', password='password123')
        edit_res = self.client.post(
            reverse('api_edit_keepsake', args=[post_id]),
            {'title': 'Updated Tea', 'caption': 'Updated sketch.'},
        )
        self.assertEqual(edit_res.status_code, 200)
        self.assertEqual(KeepsakePost.objects.get(id=post_id).title, 'Updated Tea')

        del_res = self.client.post(reverse('api_delete_keepsake', args=[post_id]))
        self.assertEqual(del_res.status_code, 200)
        self.assertEqual(KeepsakePost.objects.count(), 0)

    def test_like_and_notes_flow(self):
        post = KeepsakePost.objects.create(
            author=self.claire, caption='Morning coffee', card_style='polaroid', mood_tag='coffee'
        )
        self.client.login(username='devon', password='password123')

        like_res = self.client.post(reverse('api_toggle_like', args=[post.id]))
        self.assertTrue(like_res.json()['liked'])
        self.assertEqual(KeepsakeLike.objects.count(), 1)

        note_res = self.client.post(
            reverse('api_add_note', args=[post.id]),
            {'content': 'Great framing!'},
        )
        self.assertEqual(note_res.status_code, 201)
        note_id = note_res.json()['note']['id']
        self.assertEqual(KeepsakeNote.objects.count(), 1)

        del_note = self.client.post(reverse('api_delete_note', args=[note_id]))
        self.assertEqual(del_note.status_code, 200)
        self.assertEqual(KeepsakeNote.objects.count(), 0)

    def test_circle_follow_and_filters(self):
        claire_post = KeepsakePost.objects.create(
            author=self.claire, caption='Travel log', card_style='ticket', mood_tag='travel'
        )
        hana = User.objects.create_user(
            username='hana', email='hana@example.com', password='password123'
        )
        hana_post = KeepsakePost.objects.create(
            author=hana, caption='Sketch log', card_style='note', mood_tag='art'
        )

        self.client.login(username='devon', password='password123')
        self.assertEqual(self.client.post(reverse('api_toggle_follow', args=['devon'])).status_code, 400)

        follow_res = self.client.post(reverse('api_toggle_follow', args=['claire']))
        self.assertTrue(follow_res.json()['following'])
        self.assertTrue(CircleFollow.objects.filter(follower=self.devon, following=self.claire).exists())

        circle_res = self.client.get(reverse('wall') + '?scope=circle')
        self.assertContains(circle_res, claire_post.caption)
        self.assertNotContains(circle_res, hana_post.caption)

        mood_res = self.client.get(reverse('wall') + '?mood=art')
        self.assertContains(mood_res, hana_post.caption)
        self.assertNotContains(mood_res, claire_post.caption)
