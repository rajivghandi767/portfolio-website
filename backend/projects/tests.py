from __future__ import annotations

from django.urls import reverse
from rest_framework import status
from rest_framework.response import Response
from rest_framework.test import APITestCase

from .models import Project


class ProjectAPITests(APITestCase):
    def setUp(self) -> None:
        self.project = Project.objects.create(
            title="Test Project",
            description="Test Description",
            repo="https://github.com/test/project",
            deployed_url="https://testproject.com",
            order=1,
        )
        self.list_url = reverse("projects-list")

    def test_get_projects_list(self) -> None:
        """Test retrieving list of projects."""
        response: Response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verify pagination-free response format
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["title"], "Test Project")

    def test_get_project_detail(self) -> None:
        """Test retrieving a single project detail."""
        detail_url = reverse("projects-detail", kwargs={"pk": self.project.pk})
        response: Response = self.client.get(detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], "Test Project")
        self.assertEqual(response.data["description"], "Test Description")

    def test_limit_query_param_works_with_list_search_and_detail(self) -> None:
        Project.objects.create(
            title="Second Project",
            description="Another description",
            repo="https://github.com/test/project-2",
            deployed_url="https://testproject2.com",
            order=2,
        )

        list_resp: Response = self.client.get(f"{self.list_url}?limit=1")
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_resp.data), 1)

        ordered_resp: Response = self.client.get(
            f"{self.list_url}?ordering=-order&limit=1"
        )
        self.assertEqual(ordered_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(ordered_resp.data), 1)
        self.assertEqual(ordered_resp.data[0]["title"], "Second Project")

        detail_url = reverse("projects-detail", kwargs={"pk": self.project.pk})
        detail_resp: Response = self.client.get(f"{detail_url}?limit=1")
        self.assertEqual(detail_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_resp.data["title"], "Test Project")

    def test_switcher_query_param_filters_and_orders_switcher_projects(self) -> None:
        self.project.is_visible_switcher = True
        self.project.switcher_order = 2
        self.project.save(update_fields=["is_visible_switcher", "switcher_order"])
        Project.objects.create(
            title="Top Switcher Project",
            description="Priority switcher item",
            repo="https://github.com/test/top",
            deployed_url="https://top.example.com",
            is_visible_switcher=True,
            switcher_order=1,
            order=5,
        )
        Project.objects.create(
            title="Hidden From Switcher",
            description="Not in switcher",
            repo="https://github.com/test/hidden",
            deployed_url="https://hidden.example.com",
            is_visible_switcher=False,
            order=0,
        )

        resp: Response = self.client.get(f"{self.list_url}?switcher=true")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        titles = [item["title"] for item in resp.data]
        self.assertEqual(titles, ["Top Switcher Project", "Test Project"])
