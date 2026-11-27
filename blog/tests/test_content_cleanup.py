"""死图/死视频引用清理测试"""

from django.test import TestCase

from blog.utils.content_cleanup import cleanup_dead_media


class CleanupDeadMediaTest(TestCase):
    """将迁移遗留的死图占位/残骸统一为低调占位符"""

    def test_standard_placeholder_unified(self):
        content = '<p><strong>[图片缺失]</strong> 原图：<a href="https://www.edisoncgh.com/wp-content/uploads/2021/04/x.png">https://www.edisoncgh.com/wp-content/uploads/2021/04/x.png</a></p>'
        new, stats = cleanup_dead_media(content)
        self.assertIn('class="img-missing"', new)
        self.assertIn('href="https://www.edisoncgh.com/wp-content/uploads/2021/04/x.png"', new)
        self.assertIn('已失效', new)
        self.assertNotIn('<strong>', new)
        self.assertEqual(stats["placeholders"], 1)

    def test_placeholder_with_caption_preserves_caption(self):
        content = (
            '<p><strong>[图片缺失]</strong> 原图：<a href="https://www.edisoncgh.com/wp-content/uploads/2020/03/a.png">u</a></p>'
            '<figcaption>这个阶段完成了大致框架的搭建</figcaption></figure>'
        )
        new, stats = cleanup_dead_media(content)
        self.assertIn('class="img-missing"', new)
        # caption 应作为考古信息保留在占位符中
        self.assertIn('这个阶段完成了大致框架的搭建', new)
        # figure 残骸应被清除
        self.assertNotIn('</figure>', new)
        self.assertNotIn('<figcaption>', new)

    def test_video_figure_block_converted(self):
        content = '<figure class="wp-block-video"><video controls src="https://www.edisoncgh.com/wp-content/uploads/2020/05/v.mp4"></video></figure>'
        new, stats = cleanup_dead_media(content)
        self.assertIn('class="img-missing"', new)
        self.assertIn('视频', new)
        self.assertNotIn('<video', new)
        self.assertNotIn('<figure', new)
        self.assertEqual(stats["videos"], 1)

    def test_external_images_untouched(self):
        content = '<img src="https://www.runoob.com/wp-content/uploads/x.png" alt="下载" />'
        new, stats = cleanup_dead_media(content)
        self.assertEqual(new, content)
        self.assertEqual(stats["placeholders"], 0)
        self.assertEqual(stats["videos"], 0)

    def test_normal_content_untouched(self):
        content = "# 标题\n\n正常 **markdown** 内容与图片 ![](/media/uploads/ok.png)"
        new, stats = cleanup_dead_media(content)
        self.assertEqual(new, content)

    def test_multiple_placeholders_in_one_content(self):
        p = '<p><strong>[图片缺失]</strong> 原图：<a href="https://www.edisoncgh.com/wp-content/uploads/2021/04/x.png">u</a></p>'
        content = p + "\n一些文字\n" + p
        new, stats = cleanup_dead_media(content)
        self.assertEqual(stats["placeholders"], 2)
        self.assertEqual(new.count('class="img-missing"'), 2)
        self.assertIn("一些文字", new)
