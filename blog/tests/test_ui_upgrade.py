"""UI 升级回归测试：导航状态、首页 hero 与静态资源加载顺序"""

import re
import tempfile
from pathlib import Path

from django.conf import settings
from django.test import TestCase, override_settings
from django.utils import timezone

from blog.models import Category, Post, Tag
from blog.utils.generator import StaticSiteGenerator


class HomepageHeroTest(TestCase):
    """首页应提供站点介绍与真实统计信息"""

    def setUp(self):
        self.category = Category.objects.create(name="技术")
        self.tag = Tag.objects.create(name="Django")
        for index in range(2):
            post = Post.objects.create(
                title=f"已发布文章 {index}",
                content="正文",
                status="published",
                published_at=timezone.now(),
                category=self.category,
            )
            post.tags.add(self.tag)
        Post.objects.create(title="草稿文章", content="正文", status="draft")

    def _render_index(self):
        tmpdir = tempfile.TemporaryDirectory()
        output_dir = Path(tmpdir.name) / "output"
        with override_settings(OUTPUT_DIR=str(output_dir)):
            gen = StaticSiteGenerator()
            gen._generate_index()
        html = (output_dir / "index.html").read_text(encoding="utf-8")
        return tmpdir, html

    def test_homepage_has_hero_with_real_stats(self):
        tmpdir, html = self._render_index()
        self.addCleanup(tmpdir.cleanup)

        self.assertIn('class="hero"', html)
        self.assertIn('class="hero-stats"', html)
        self.assertIn('class="hero-stat-number">2<', html)
        self.assertIn('class="hero-stat-label">博文<', html)
        self.assertIn('class="hero-stat-number">1<', html)
        self.assertIn('class="hero-stat-label">分类<', html)

    def test_hero_excludes_draft_posts_from_stats(self):
        tmpdir, html = self._render_index()
        self.addCleanup(tmpdir.cleanup)

        stats = re.search(r'<dl class="hero-stats".*?</dl>', html, re.S)
        self.assertIsNotNone(stats)
        self.assertNotIn('hero-stat-number">3<', stats.group(0))


class NavbarActiveStateTest(TestCase):
    """导航栏应标记当前页，且主题按钮位于菜单之后"""

    def setUp(self):
        Post.objects.create(
            title="已发布文章",
            content="正文",
            status="published",
            published_at=timezone.now(),
        )

    def _render_page(self, method_name, output_name):
        tmpdir = tempfile.TemporaryDirectory()
        output_dir = Path(tmpdir.name) / "output"
        with override_settings(OUTPUT_DIR=str(output_dir)):
            gen = StaticSiteGenerator()
            getattr(gen, method_name)()
        html = (output_dir / output_name).read_text(encoding="utf-8")
        return tmpdir, html

    def test_home_nav_is_active_and_theme_toggle_is_after_menu(self):
        tmpdir, html = self._render_page("_generate_index", "index.html")
        self.addCleanup(tmpdir.cleanup)

        nav = html[html.find('<nav class="navbar">') : html.find("</nav>")]
        self.assertEqual(nav.count('aria-current="page"'), 1)
        self.assertRegex(nav, r'<a[^>]*aria-current="page"[^>]*>首页</a>')
        self.assertLess(nav.find('id="navMenu"'), nav.find('class="theme-toggle"'))

    def test_posts_nav_is_active_on_posts_page(self):
        tmpdir, html = self._render_page("_generate_posts", "posts.html")
        self.addCleanup(tmpdir.cleanup)

        nav = html[html.find('<nav class="navbar">') : html.find("</nav>")]
        self.assertEqual(nav.count('aria-current="page"'), 1)
        self.assertRegex(nav, r'<a[^>]*aria-current="page"[^>]*>博文</a>')


class StaticAssetRegressionTest(TestCase):
    """静态资源应使用标准加载顺序，避免末尾 @import 造成级联隐患"""

    def test_highlight_css_is_linked_after_main_css_instead_of_imported(self):
        main_css = (Path(settings.STATIC_SRC_DIR) / "css" / "main.css").read_text(
            encoding="utf-8"
        )
        base_html = (Path(settings.SITE_TEMPLATES_DIR) / "base.html").read_text(
            encoding="utf-8"
        )

        self.assertNotIn("@import", main_css)
        self.assertIn("css/highlight.css", base_html)
        self.assertLess(base_html.find("css/main.css"), base_html.find("css/highlight.css"))

    def test_back_to_top_has_theme_owned_styles(self):
        main_css = (Path(settings.STATIC_SRC_DIR) / "css" / "main.css").read_text(
            encoding="utf-8"
        )

        self.assertIn(".back-to-top", main_css)
        self.assertIn(".back-to-top.is-visible", main_css)

    def test_dark_highlight_rules_do_not_apply_in_light_theme(self):
        highlight_css = (
            Path(settings.STATIC_SRC_DIR) / "css" / "highlight.css"
        ).read_text(encoding="utf-8")
        dark_block = highlight_css.split("/* ===== 深色主题 ===== */")[1].split(
            "/* ===== 浅色主题 ===== */"
        )[0]

        dark_rule_lines = [
            line for line in dark_block.splitlines() if line.startswith(":root")
        ]
        self.assertEqual(dark_rule_lines, [])

    def test_html_defaults_to_dark_theme_before_javascript_runs(self):
        base_html = (Path(settings.SITE_TEMPLATES_DIR) / "base.html").read_text(
            encoding="utf-8"
        )

        self.assertIn('<html lang="zh-CN" data-theme="dark">', base_html)
