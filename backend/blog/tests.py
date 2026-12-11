from __future__ import annotations

import io
from PIL import Image
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.signing import TimestampSigner
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Category, Post

User = get_user_model()


def get_test_image(width: int = 250, height: int = 180, name: str = "blog_test.jpg") -> SimpleUploadedFile:
    file = io.BytesIO()
    image = Image.new("RGB", (width, height), color="green")
    image.save(file, format="JPEG")
    file.seek(0)
    return SimpleUploadedFile(name, file.read(), content_type="image/jpeg")


class BlogModelAndAPITests(APITestCase):
    def test_save_with_image_populates_dimensions(self) -> None:
        img = get_test_image(width=300, height=150, name="cover.jpg")
        post = Post.objects.create(
            title="Optimizing Cloud Storage",
            body="Educational post content goes here.",
            image=img,
        )
        self.assertEqual(post.image_width, 300)
        self.assertEqual(post.image_height, 150)
        self.assertEqual(post.slug, "optimizing-cloud-storage")

    def test_save_without_image_leaves_dimensions_none(self) -> None:
        post = Post.objects.create(
            title="Text Only Post",
            body="Post without an image.",
        )
        self.assertIsNone(post.image_width)
        self.assertIsNone(post.image_height)

    def test_get_post_list_api(self) -> None:
        Post.objects.create(
            title="Published Post",
            body="Some text.",
            status=Post.StatusChoices.PUBLISHED,
        )
        url = reverse("post-list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_post_preview_list_is_disabled(self) -> None:
        Post.objects.create(
            title="Secret Draft",
            body="Unpublished content",
            status=Post.StatusChoices.DRAFT,
        )
        response = self.client.get("/api/post-preview/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_post_preview_blocks_unauthenticated_and_non_staff_users(self) -> None:
        draft = Post.objects.create(
            title="Secret Draft",
            body="Unpublished content",
            status=Post.StatusChoices.DRAFT,
        )
        url = reverse("post-preview-detail", kwargs={"pk": draft.slug})

        anon_resp = self.client.get(url)
        self.assertEqual(anon_resp.status_code, status.HTTP_403_FORBIDDEN)

        regular_user = User.objects.create_user(
            username="reader", password="password123", is_staff=False
        )
        self.client.force_authenticate(user=regular_user)
        user_resp = self.client.get(url)
        self.assertEqual(user_resp.status_code, status.HTTP_403_FORBIDDEN)

        staff_user = User.objects.create_user(
            username="editor", password="password123", is_staff=True
        )
        self.client.force_authenticate(user=staff_user)
        staff_resp = self.client.get(url)
        self.assertEqual(staff_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(staff_resp.data["title"], "Secret Draft")

    def test_post_preview_token_is_scoped_to_specific_post(self) -> None:
        draft_a = Post.objects.create(
            title="Draft Alpha",
            body="Alpha body",
            status=Post.StatusChoices.DRAFT,
        )
        draft_b = Post.objects.create(
            title="Draft Beta",
            body="Beta body",
            status=Post.StatusChoices.DRAFT,
        )
        token_a = TimestampSigner().sign(draft_a.slug or str(draft_a.pk))

        ok_resp = self.client.get(
            f"{reverse('post-preview-detail', kwargs={'pk': draft_a.slug})}?token={token_a}"
        )
        self.assertEqual(ok_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(ok_resp.data["title"], "Draft Alpha")

        replay_resp = self.client.get(
            f"{reverse('post-preview-detail', kwargs={'pk': draft_b.slug})}?token={token_a}"
        )
        self.assertEqual(replay_resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_post_list_supports_limit_and_tag_filter(self) -> None:
        cat_devops = Category.objects.create(name="DevOps")
        cat_python = Category.objects.create(name="Python")
        p1 = Post.objects.create(
            title="Post One",
            body="First body",
            status=Post.StatusChoices.PUBLISHED,
        )
        p1.categories.add(cat_devops)
        p2 = Post.objects.create(
            title="Post Two",
            body="Second body",
            status=Post.StatusChoices.PUBLISHED,
        )
        p2.categories.add(cat_python)

        limited = self.client.get(f"{reverse('post-list')}?limit=1")
        self.assertEqual(limited.status_code, status.HTTP_200_OK)
        self.assertEqual(len(limited.data), 1)

        tagged = self.client.get(f"{reverse('post-list')}?tag=DevOps")
        self.assertEqual(tagged.status_code, status.HTTP_200_OK)
        self.assertEqual(len(tagged.data), 1)
        self.assertEqual(tagged.data[0]["title"], "Post One")

    @override_settings(CACHE_TTL=300)
    def test_post_save_invalidates_api_and_seo_cache_without_clearing_sessions(self) -> None:
        cache.clear()
        cache.set("django.contrib.sessions.cache_sentinel", "keep-alive", timeout=300)

        with self.captureOnCommitCallbacks(execute=True):
            post = Post.objects.create(
                title="Initial Title",
                body="Initial body content.",
                status=Post.StatusChoices.PUBLISHED,
            )

        list_url = reverse("post-list")
        seo_url = reverse("seo-blog-post", kwargs={"slug": post.slug})

        # First reads populate Redis/LocMem cache; second reads should hit cache with 0 DB queries.
        first_api = self.client.get(list_url)
        self.assertEqual(first_api.data[0]["title"], "Initial Title")
        with self.assertNumQueries(0):
            cached_api = self.client.get(list_url)
            self.assertEqual(cached_api.data[0]["title"], "Initial Title")

        first_seo = self.client.get(seo_url)
        self.assertContains(first_seo, "Initial Title")
        with self.assertNumQueries(0):
            cached_seo = self.client.get(seo_url)
            self.assertContains(cached_seo, "Initial Title")

        # Updating the post rotates only the blog cache namespace token.
        with self.captureOnCommitCallbacks(execute=True):
            post.title = "Updated Title"
            post.save()

        refreshed_api = self.client.get(list_url)
        self.assertEqual(refreshed_api.data[0]["title"], "Updated Title")
        refreshed_seo = self.client.get(seo_url)
        self.assertContains(refreshed_seo, "Updated Title")

        # Unrelated keys (such as Admin session entries) remain intact.
        self.assertEqual(
            cache.get("django.contrib.sessions.cache_sentinel"), "keep-alive"
        )
