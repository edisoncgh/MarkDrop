"""图片上传与静态输出链路测试"""

import tempfile
from pathlib import Path

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone

from blog.models import Post


def make_test_image(fmt="PNG"):
    """构造最小合法图片字节"""
    if fmt == "PNG":
        # 1x1 透明 PNG
        return (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
            b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01"
            b"\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
        )
    raise ValueError(fmt)


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class ImageUploadApiTest(TestCase):
    """POST /api/upload-image/ 接收编辑器上传的图片"""

    def setUp(self):
        self.user = User.objects.create_superuser("admin", "a@b.c", "pw")

    def test_upload_valid_image_returns_filepath(self):
        self.client.force_login(self.user)
        img = SimpleUploadedFile("test.png", make_test_image(), content_type="image/png")
        resp = self.client.post("/api/upload-image/", {"image": img})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("data", data)
        self.assertIn("filePath", data["data"])
        self.assertTrue(data["data"]["filePath"].startswith("/media/uploads/"))

        # 文件应真实落盘
        from django.conf import settings
        rel = data["data"]["filePath"].replace("/media/", "")
        self.assertTrue((Path(settings.MEDIA_ROOT) / rel).exists())

    def test_upload_rejects_non_image(self):
        self.client.force_login(self.user)
        bad = SimpleUploadedFile("evil.txt", b"not an image", content_type="text/plain")
        resp = self.client.post("/api/upload-image/", {"image": bad})
        self.assertEqual(resp.status_code, 400)

    def test_upload_requires_file(self):
        self.client.force_login(self.user)
        resp = self.client.post("/api/upload-image/", {})
        self.assertEqual(resp.status_code, 400)

    def test_upload_requires_login(self):
        img = SimpleUploadedFile("test.png", make_test_image(), content_type="image/png")
        resp = self.client.post("/api/upload-image/", {"image": img})
        # staff_member_required 未登录应重定向或 403/302
        self.assertIn(resp.status_code, (302, 403))


class GeneratorMediaTest(TestCase):
    """生成器应复制 media 并把博文内的 /media/ 引用重写为相对路径"""

    def test_media_copied_and_urls_rewritten(self):
        with tempfile.TemporaryDirectory() as media_root, tempfile.TemporaryDirectory() as out_dir:
            # 准备 media 文件
            upload_dir = Path(media_root) / "uploads"
            upload_dir.mkdir()
            (upload_dir / "pic.png").write_bytes(make_test_image())

            with override_settings(MEDIA_ROOT=media_root, OUTPUT_DIR=out_dir):
                Post.objects.create(
                    title="带图文章",
                    content="![图](/media/uploads/pic.png)",
                    status="published",
                    published_at=timezone.now(),
                )

                from blog.utils.generator import StaticSiteGenerator

                gen = StaticSiteGenerator()
                gen.output_dir = Path(out_dir)
                gen._copy_media()
                gen._generate_posts()

                # media 应复制到输出
                self.assertTrue((Path(out_dir) / "media" / "uploads" / "pic.png").exists())

                # 博文 HTML 中的 /media/ 应重写为相对路径 ../../media/
                post = Post.objects.first()
                page = Path(out_dir) / "posts" / str(post.published_at.year) / f"{post.slug}.html"
                html = page.read_text(encoding="utf-8")
                self.assertIn('src="../../media/uploads/pic.png"', html)
                self.assertNotIn('src="/media/', html)
