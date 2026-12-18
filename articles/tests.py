"""API tests: roles, subscriptions, approval, deletion and newsletters."""

from unittest.mock import patch

from django.contrib.auth.models import Group
from rest_framework.test import APITestCase

from .models import Article, Newsletter, User


class NewsAPITestCase(APITestCase):
    """Shared test data for every API test."""

    def make_user(self, username, role):
        """Create a user with a role and put them in the matching group."""
        user = User.objects.create_user(
            username=username,
            password="testpass123",
            email=f"{username}@example.com",
            role=role,
        )
        user.groups.add(Group.objects.get(name=role.capitalize()))
        return user

    def setUp(self):
        """Create one user per role, a subscription and three articles."""
        self.reader = self.make_user("reader", "reader")
        self.journalist = self.make_user("journo", "journalist")
        self.other_journalist = self.make_user("journo2", "journalist")
        self.editor = self.make_user("editor", "editor")

        self.reader.subscribed_journalists.add(self.journalist)

        self.followed_article = Article.objects.create(
            title="Followed",
            content="x",
            author=self.journalist,
            approved=True,
        )
        self.other_article = Article.objects.create(
            title="Not followed",
            content="x",
            author=self.other_journalist,
            approved=True,
        )
        self.draft = Article.objects.create(
            title="Draft", content="x", author=self.journalist, approved=False
        )

    def test_list_requires_login(self):
        """A guest cannot list articles."""
        response = self.client.get("/api/articles/")
        self.assertEqual(response.status_code, 401)

    def test_reader_sees_only_approved(self):
        """GET /api/articles/ returns approved articles only."""
        self.client.force_authenticate(user=self.reader)
        response = self.client.get("/api/articles/")
        self.assertEqual(response.status_code, 200)
        titles = [a["title"] for a in response.data]
        self.assertNotIn("Draft", titles)

    def test_reader_gets_only_subscribed(self):
        """Subscribed endpoint returns only followed journalists' articles."""
        self.client.force_authenticate(user=self.reader)
        response = self.client.get("/api/articles/subscribed/")
        titles = [a["title"] for a in response.data]
        self.assertIn("Followed", titles)
        self.assertNotIn("Not followed", titles)

    def test_journalist_can_create(self):
        """A journalist can POST an article; it starts unapproved."""
        self.client.force_authenticate(user=self.journalist)
        response = self.client.post(
            "/api/articles/", {"title": "New", "content": "Body"}
        )
        self.assertEqual(response.status_code, 201)
        self.assertFalse(response.data["approved"])

    def test_reader_cannot_create(self):
        """A reader cannot POST an article."""
        self.client.force_authenticate(user=self.reader)
        response = self.client.post(
            "/api/articles/", {"title": "New", "content": "Body"}
        )
        self.assertEqual(response.status_code, 403)

    def test_editor_can_delete(self):
        """An editor can delete any article."""
        self.client.force_authenticate(user=self.editor)
        response = self.client.delete(f"/api/articles/{self.draft.pk}/")
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Article.objects.filter(pk=self.draft.pk).exists())

    def test_journalist_cannot_delete_others(self):
        """A journalist cannot delete another journalist's article."""
        self.client.force_authenticate(user=self.other_journalist)
        response = self.client.delete(
            f"/api/articles/{self.followed_article.pk}/"
        )
        self.assertEqual(response.status_code, 403)

    @patch("articles.api_views.post_to_api")
    @patch("articles.api_views.email_subscribers")
    def test_editor_can_approve(self, mock_email, mock_post):
        """Approving sets approved=True, emails subscribers and logs it."""
        self.client.force_authenticate(user=self.editor)
        response = self.client.post(f"/api/articles/{self.draft.pk}/approve/")
        self.assertEqual(response.status_code, 200)

        self.draft.refresh_from_db()
        self.assertTrue(self.draft.approved)
        mock_email.assert_called_once_with(self.draft)
        mock_post.assert_called_once()

    @patch("articles.api_views.email_subscribers")
    def test_journalist_cannot_approve(self, mock_email):
        """Only editor can approve; nothing is emailed."""
        self.client.force_authenticate(user=self.journalist)
        response = self.client.post(f"/api/articles/{self.draft.pk}/approve/")
        self.assertEqual(response.status_code, 403)
        mock_email.assert_not_called()

    def test_newsletter_list(self):
        """Newsletters are listed with their articles."""
        newsletter = Newsletter.objects.create(
            title="Weekly", author=self.journalist
        )
        newsletter.articles.add(self.followed_article)
        self.client.force_authenticate(user=self.reader)
        response = self.client.get("/api/newsletters/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data[0]["title"], "Weekly")
        self.assertIn(self.followed_article.pk, response.data[0]["articles"])

    def test_token_login(self):
        """POST /api/token/ returns a token for valid credentials."""
        response = self.client.post(
            "/api/token/", {"username": "reader", "password": "testpass123"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("token", response.data)

    def test_journalist_can_update_own(self):
        """A journalist can PUT changes to their own article."""
        self.client.force_authenticate(user=self.journalist)
        response = self.client.put(
            f"/api/articles/{self.draft.pk}/",
            {"title": "Updated", "content": "New body"},
        )
        self.assertEqual(response.status_code, 200)
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.title, "Updated")

    def test_token_login_wrong_password(self):
        """Wrong credentials do not get a token."""
        response = self.client.post(
            "/api/token/", {"username": "reader", "password": "wrong"}
        )
        self.assertEqual(response.status_code, 400)
