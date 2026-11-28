"""博文置顶功能测试"""

import tempfile
from pathlib import Path

from django.test import TestCase, override_settings
from django.utils import timezone

from blog.models import Post
from blog.utils.generator import StaticSiteGenerator


class PostPinningTest(TestCase):
    def _render(self, method_name, output_name):
        tmpdir = tempfile.TemporaryDirectory()
        output_dir = Path(tmpdir.name) / "output"
        with override_settings(OUTPUT_DIR=str(output_dir)):
            StaticSiteGenerator().__getattribute__(method_name)()
        return tmpdir, (output_dir / output_name).read_text(encoding="utf-8")

    def test_is_pinned_defaults_to_false(self):
        post = Post.objects.create(title="普通文章", content="正文")
        self.assertFalse(post.is_pinned)

    def test_pinned_post_sorts_before_newer_unpinned_post_on_homepage(self):
        older = timezone.now() - timezone.timedelta(days=10)
        pinned = Post.objects.create(
            title="置顶旧文", content="正文", status="published", published_at=older, is_pinned=True
        )
        newer = Post.objects.create(
            title="普通新文", content="正文", status="published", published_at=timezone.now()
        )

        tmpdir, html = self._render("_generate_index", "index.html")
        self.addCleanup(tmpdir.cleanup)

        self.assertLess(html.index(pinned.title), html.index(newer.title))
        self.assertIn("置顶", html)
    def test_post_admin_exposes_is_pinned(self):
        from django.contrib.admin.sites import AdminSite
        from blog.admin import PostAdmin

        model_admin = PostAdmin(Post, AdminSite())
        first_fields = model_admin.fieldsets[0][1]["fields"]
        self.assertIn("is_pinned", first_fields)
        self.assertIn("is_pinned", model_admin.list_display)

