"""站点配置相关测试"""

from django.test import TestCase
from django.utils import timezone

from blog.models import Post, SiteConfig


class SiteDaysTest(TestCase):
    """关于页"博客天数"应自动计算为开博至今的天数"""

    def test_days_computed_from_oldest_published_post(self):
        from blog.utils.generator import StaticSiteGenerator

        oldest = timezone.now() - timezone.timedelta(days=1000)
        Post.objects.create(
            title="最早的文章",
            content="content",
            status="published",
            published_at=oldest,
        )
        Post.objects.create(
            title="新文章",
            content="content",
            status="published",
            published_at=timezone.now(),
        )

        gen = StaticSiteGenerator()
        days = int(gen.site_config["days"])
        # 1000 天前开博，天数应在 [1000, 1001] 区间
        self.assertGreaterEqual(days, 1000)
        self.assertLessEqual(days, 1001)

    def test_days_fallback_when_no_posts(self):
        """没有任何博文时回退到 site.days 配置或默认值"""
        from blog.utils.generator import StaticSiteGenerator

        gen = StaticSiteGenerator()
        self.assertEqual(gen.site_config["days"], "365")

    def test_days_manual_config_ignored_when_posts_exist(self):
        """有博文时以最早发布时间为准，不采用手工配置"""
        from blog.utils.generator import StaticSiteGenerator

        SiteConfig.set("site.days", "9999")
        oldest = timezone.now() - timezone.timedelta(days=500)
        Post.objects.create(
            title="文章",
            content="content",
            status="published",
            published_at=oldest,
        )

        gen = StaticSiteGenerator()
        days = int(gen.site_config["days"])
        self.assertLess(days, 1000)


class AboutContentRenderTest(TestCase):
    """关于页内容应支持 Markdown 渲染"""

    def test_about_content_markdown_is_rendered(self):
        from unittest.mock import patch

        from blog.utils.generator import StaticSiteGenerator

        SiteConfig.set("about.content", "# 标题\n\n**加粗** 正文")

        gen = StaticSiteGenerator()
        with patch.object(gen, "_write_page") as mock_write:
            gen._generate_about()

        self.assertTrue(mock_write.called)
        html = mock_write.call_args[0][1]
        # markdown 渲染后应包含 <strong> 而非裸露的 **
        self.assertIn("<strong>", html)
        self.assertNotIn("**加粗**", html)
