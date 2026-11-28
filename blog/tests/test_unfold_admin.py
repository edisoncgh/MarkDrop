"""django-unfold 后台迁移回归测试"""

from unittest.mock import patch

from django.conf import settings
from django.contrib import admin
from django.contrib.auth.models import User
from django.test import TestCase
from unfold.sites import UnfoldAdminSite

from blog.models import Post, SiteConfig


class UnfoldSetupTest(TestCase):
    def test_unfold_replaces_simpleui_before_admin(self):
        self.assertIn("unfold", settings.INSTALLED_APPS)
        self.assertNotIn("simpleui", settings.INSTALLED_APPS)
        self.assertLess(
            settings.INSTALLED_APPS.index("unfold"),
            settings.INSTALLED_APPS.index("django.contrib.admin"),
        )

    def test_admin_site_is_unfold_site(self):
        self.assertIsInstance(admin.site, UnfoldAdminSite)


class UnfoldSubmitLineActionsTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_superuser("admin", "a@b.c", "pw")
        self.client.force_login(self.user)

    def test_post_add_form_renders_native_static_actions(self):
        response = self.client.get("/admin/blog/post/add/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="blog_post_save_and_generate_static"', html=False)
        self.assertContains(response, 'name="blog_post_save_and_publish_static"', html=False)
        self.assertContains(response, "保存并生成静态页面")
        self.assertContains(response, "保存并发布上线")

    def test_site_config_add_form_renders_native_static_actions(self):
        response = self.client.get("/admin/blog/siteconfig/add/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="blog_siteconfig_save_and_generate_static"', html=False)
        self.assertContains(response, 'name="blog_siteconfig_save_and_publish_static"', html=False)

    def test_native_save_and_generate_triggers_generator(self):
        config = SiteConfig.objects.create(key="about", value="旧内容")

        with patch("blog.admin.StaticSiteGenerator") as mock_gen:
            response = self.client.post(
                f"/admin/blog/siteconfig/{config.pk}/change/",
                {
                    "key": "about",
                    "value": "新内容",
                    "description": "",
                    "blog_siteconfig_save_and_generate_static": "1",
                },
            )

        self.assertEqual(response.status_code, 302)
        mock_gen.return_value.generate_all.assert_called_once_with()


class AdminDashboardTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_superuser("admin", "a@b.c", "pw")
        self.client.force_login(self.user)

    def test_dashboard_shows_writing_and_publishing_workflow(self):
        Post.objects.create(title="已发布", content="正文", status="published")
        Post.objects.create(title="草稿", content="正文", status="draft")

        response = self.client.get("/admin/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "写新博文")
        self.assertContains(response, "生成静态页面")
        self.assertContains(response, "生成并发布上线")
        self.assertContains(response, "已发布博文")
        self.assertContains(response, "草稿")

    def test_dashboard_generate_requires_post(self):
        response = self.client.get("/admin-actions/generate/")
        self.assertEqual(response.status_code, 405)

    def test_dashboard_generate_calls_generator(self):
        with patch("blog.views.StaticSiteGenerator") as mock_gen:
            response = self.client.post("/admin-actions/generate/")

        self.assertEqual(response.status_code, 302)
        mock_gen.return_value.generate_all.assert_called_once_with()

    def test_dashboard_publish_calls_generate_then_push(self):
        with patch("blog.views.StaticSiteGenerator") as mock_gen:
            with patch("blog.views.call_command") as mock_call:
                response = self.client.post("/admin-actions/publish/")

        self.assertEqual(response.status_code, 302)
        mock_gen.return_value.generate_all.assert_called_once_with()
        mock_call.assert_called_once()
        self.assertEqual(mock_call.call_args.args[0], "push")


class SubmitLineM2MOrderingTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_superuser("admin", "a@b.c", "pw")
        self.client.force_login(self.user)

    def test_generate_action_runs_after_tags_are_saved(self):
        from blog.models import Tag

        tag = Tag.objects.create(name="python")
        post = Post.objects.create(title="测试", content="正文", status="published")
        tag_ids_when_generate = []

        def capture_generate():
            tag_ids_when_generate.extend(post.tags.values_list("pk", flat=True))

        with patch("blog.admin.StaticSiteGenerator") as mock_gen:
            mock_gen.return_value.generate_all.side_effect = capture_generate
            response = self.client.post(
                f"/admin/blog/post/{post.pk}/change/",
                {
                    "title": "测试",
                    "content": "正文",
                    "status": "published",
                    "tags": [str(tag.pk)],
                    "blog_post_save_and_generate_static": "1",
                },
            )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(tag_ids_when_generate, [tag.pk])
