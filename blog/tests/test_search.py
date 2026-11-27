"""搜索索引与搜索页生成测试"""

import json
import tempfile
from pathlib import Path

from django.test import TestCase, override_settings
from django.utils import timezone

from blog.models import Post


class SearchIndexTest(TestCase):
    """生成器应输出 search-index.json 供前端纯静态搜索"""

    def _make_post(self, title, content="正文内容", status="published", days_ago=0):
        return Post.objects.create(
            title=title,
            content=content,
            status=status,
            published_at=timezone.now() - timezone.timedelta(days=days_ago),
        )

    def _generate_index(self, tmpdir):
        from blog.utils.generator import StaticSiteGenerator

        with override_settings(OUTPUT_DIR=tmpdir):
            gen = StaticSiteGenerator()
            gen.output_dir = Path(tmpdir)
            gen._generate_search_index()
            index_path = Path(tmpdir) / "search-index.json"
            self.assertTrue(index_path.exists(), "search-index.json 应被生成")
            return json.loads(index_path.read_text(encoding="utf-8"))

    def test_index_is_valid_json_with_required_fields(self):
        self._make_post("测试文章")
        with tempfile.TemporaryDirectory() as tmpdir:
            data = self._generate_index(tmpdir)

        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 1)
        item = data[0]
        for key in ("t", "u", "d", "x"):
            self.assertIn(key, item, f"缺少字段 {key}")
        self.assertEqual(item["t"], "测试文章")
        self.assertTrue(item["u"].startswith("posts/"))

    def test_index_text_is_stripped_of_html(self):
        self._make_post("文章", content="**加粗** 和 `代码`")
        with tempfile.TemporaryDirectory() as tmpdir:
            data = self._generate_index(tmpdir)

        text = data[0]["x"]
        self.assertNotIn("<strong>", text)
        self.assertNotIn("<code>", text)
        self.assertIn("加粗", text)

    def test_index_excludes_drafts(self):
        self._make_post("已发布")
        self._make_post("草稿", status="draft")
        with tempfile.TemporaryDirectory() as tmpdir:
            data = self._generate_index(tmpdir)

        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["t"], "已发布")

    def test_search_page_is_generated(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            from blog.utils.generator import StaticSiteGenerator

            with override_settings(OUTPUT_DIR=tmpdir):
                gen = StaticSiteGenerator()
                gen.output_dir = Path(tmpdir)
                gen._generate_search_page()
                page = Path(tmpdir) / "search.html"
                self.assertTrue(page.exists(), "search.html 应被生成")
                html = page.read_text(encoding="utf-8")
                self.assertIn("search-index.json", html)
