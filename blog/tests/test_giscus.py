"""Giscus 评论集成测试"""

import tempfile
from pathlib import Path

from django.test import TestCase, override_settings
from django.utils import timezone

from blog.models import Post, SiteConfig


class GiscusIntegrationTest(TestCase):
    """博文页应根据站点配置渲染 Giscus 评论区"""

    def _make_post(self):
        return Post.objects.create(
            title="测试文章",
            content="正文",
            status="published",
            published_at=timezone.now(),
        )

    def _render_post_page(self, tmpdir):
        from blog.utils.generator import StaticSiteGenerator

        with override_settings(OUTPUT_DIR=tmpdir):
            gen = StaticSiteGenerator()
            gen.output_dir = Path(tmpdir)
            gen._generate_posts()
            post = Post.objects.filter(status="published").first()
            page = Path(tmpdir) / "posts" / str(post.published_at.year) / f"{post.slug}.html"
            self.assertTrue(page.exists())
            return page.read_text(encoding="utf-8")

    def test_no_giscus_when_not_configured(self):
        """未配置 giscus 时不渲染评论区"""
        self._make_post()
        with tempfile.TemporaryDirectory() as tmpdir:
            html = self._render_post_page(tmpdir)
        self.assertNotIn("giscus.app", html)

    def test_giscus_rendered_when_configured(self):
        """配置完整时渲染 giscus 脚本与正确的 data 属性"""
        self._make_post()
        SiteConfig.set("giscus.repo", "edisoncgh/edisoncgh.github.io")
        SiteConfig.set("giscus.repo_id", "R_test123")
        SiteConfig.set("giscus.category", "General")
        SiteConfig.set("giscus.category_id", "DIC_test456")

        with tempfile.TemporaryDirectory() as tmpdir:
            html = self._render_post_page(tmpdir)

        self.assertIn("giscus.app/client.js", html)
        self.assertIn('data-repo="edisoncgh/edisoncgh.github.io"', html)
        self.assertIn('data-repo-id="R_test123"', html)
        self.assertIn('data-category="General"', html)
        self.assertIn('data-category-id="DIC_test456"', html)

    def test_giscus_not_rendered_with_partial_config(self):
        """配置不完整时不渲染（避免页面加载报错）"""
        self._make_post()
        SiteConfig.set("giscus.repo", "edisoncgh/edisoncgh.github.io")
        # 缺少 repo_id / category_id

        with tempfile.TemporaryDirectory() as tmpdir:
            html = self._render_post_page(tmpdir)

        self.assertNotIn("giscus.app", html)
