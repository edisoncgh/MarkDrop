"""RSS/Atom feed 生成测试"""

import xml.etree.ElementTree as ET
from pathlib import Path
import tempfile

from django.test import TestCase, override_settings
from django.utils import timezone

from blog.models import Post, SiteConfig

ATOM_NS = "{http://www.w3.org/2005/Atom}"


class FeedGenerationTest(TestCase):
    """生成器应输出合法的 Atom feed.xml"""

    def _make_post(self, title, days_ago=0):
        return Post.objects.create(
            title=title,
            content="正文 **markdown** 内容",
            status="published",
            published_at=timezone.now() - timezone.timedelta(days=days_ago),
        )

    def _generate_feed_root(self, gen, tmpdir):
        gen.output_dir = Path(tmpdir)
        gen._generate_feed()
        feed_path = Path(tmpdir) / "feed.xml"
        self.assertTrue(feed_path.exists(), "feed.xml 应被生成")
        return ET.parse(feed_path).getroot()

    def test_feed_is_valid_atom_xml(self):
        self._make_post("测试文章")
        SiteConfig.set("site.url", "https://www.example.com")
        SiteConfig.set("site.title", "测试博客")

        from blog.utils.generator import StaticSiteGenerator

        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(OUTPUT_DIR=tmpdir):
                gen = StaticSiteGenerator()
                root = self._generate_feed_root(gen, tmpdir)

        self.assertEqual(root.tag, f"{ATOM_NS}feed")
        title = root.find(f"{ATOM_NS}title")
        self.assertEqual(title.text, "测试博客")

    def test_feed_contains_post_entries_with_absolute_links(self):
        post = self._make_post("我的文章", days_ago=1)
        SiteConfig.set("site.url", "https://www.example.com")

        from blog.utils.generator import StaticSiteGenerator

        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(OUTPUT_DIR=tmpdir):
                gen = StaticSiteGenerator()
                root = self._generate_feed_root(gen, tmpdir)

        entries = root.findall(f"{ATOM_NS}entry")
        self.assertEqual(len(entries), 1)

        entry = entries[0]
        self.assertEqual(entry.find(f"{ATOM_NS}title").text, "我的文章")
        link = entry.find(f"{ATOM_NS}link").get("href")
        self.assertTrue(link.startswith("https://www.example.com/posts/"))
        self.assertIn(post.slug, link)

    def test_feed_excludes_draft_posts(self):
        self._make_post("已发布")
        Post.objects.create(title="草稿", content="x", status="draft")
        SiteConfig.set("site.url", "https://www.example.com")

        from blog.utils.generator import StaticSiteGenerator

        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(OUTPUT_DIR=tmpdir):
                gen = StaticSiteGenerator()
                root = self._generate_feed_root(gen, tmpdir)

        entries = root.findall(f"{ATOM_NS}entry")
        self.assertEqual(len(entries), 1)

    def test_feed_limits_to_recent_20_posts(self):
        for i in range(25):
            self._make_post(f"文章{i}", days_ago=i)
        SiteConfig.set("site.url", "https://www.example.com")

        from blog.utils.generator import StaticSiteGenerator

        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(OUTPUT_DIR=tmpdir):
                gen = StaticSiteGenerator()
                root = self._generate_feed_root(gen, tmpdir)

        entries = root.findall(f"{ATOM_NS}entry")
        self.assertEqual(len(entries), 20)
