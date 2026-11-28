"""非博文内容保存后的静态生成/发布入口测试"""

from unittest.mock import patch

from django.contrib.admin.sites import AdminSite
from django.contrib.auth.models import User
from django.test import TestCase

from blog.admin import CategoryAdmin, FriendLinkAdmin, MomentAdmin, PostAdmin, SiteConfigAdmin, TagAdmin
from blog.models import Category, FriendLink, Moment, Post, SiteConfig, Tag


class StaticPublishControlsTest(TestCase):
    def test_content_admins_include_publish_script(self):
        site = AdminSite()
        admins = [
            CategoryAdmin(Category, site),
            TagAdmin(Tag, site),
            MomentAdmin(Moment, site),
            FriendLinkAdmin(FriendLink, site),
            SiteConfigAdmin(SiteConfig, site),
            PostAdmin(Post, site),
        ]
        for model_admin in admins:
            with self.subTest(admin=model_admin.__class__.__name__):
                self.assertIn("/static/js/admin-save-generate.js", str(model_admin.media))

    def test_site_config_save_and_generate_triggers_generator(self):
        user = User.objects.create_superuser("admin", "a@b.c", "pw")
        self.client.force_login(user)
        config = SiteConfig.objects.create(key="about", value="旧内容")

        with patch("blog.admin.StaticSiteGenerator") as mock_gen:
            response = self.client.post(
                f"/admin/blog/siteconfig/{config.pk}/change/",
                {
                    "key": "about",
                    "value": "新内容",
                    "description": "",
                    "_save_and_generate": "1",
                },
            )

        self.assertEqual(response.status_code, 302)
        mock_gen.return_value.generate_all.assert_called_once_with()
