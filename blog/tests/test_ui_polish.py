"""UI 打磨的正确性修复测试：摘录净化 + 遗留代码高亮"""

from django.test import TestCase

from blog.templatetags.blog_extras import smart_excerpt
from blog.utils.legacy_highlight import highlight_legacy_pres


class SmartExcerptTest(TestCase):
    """首页摘录应干净可读"""

    def test_strips_html_tags_before_truncate(self):
        content = '<p>这是一段<strong>正常</strong>的文字内容，用于测试摘录效果。</p>'
        result = smart_excerpt(content, 20)
        self.assertNotIn("<", result)
        self.assertIn("正常", result)

    def test_decodes_html_entities(self):
        content = '<pre><code class="language-cpp">vector&lt;int&gt; tree;</code></pre><p>正文内容在这里</p>'
        result = smart_excerpt(content, 50)
        self.assertNotIn("&lt;", result)
        self.assertNotIn("&gt;", result)

    def test_removes_code_blocks_entirely(self):
        content = '<p>前面的说明文字。</p><pre><code class="language-cpp">class NumArray { int x; }</code></pre><p>后面的说明。</p>'
        result = smart_excerpt(content, 100)
        self.assertNotIn("NumArray", result)
        self.assertIn("说明文字", result)

    def test_collapses_whitespace(self):
        content = "<p>多行\n\n文本</p>   散乱    空格"
        result = smart_excerpt(content, 100)
        self.assertNotIn("\n", result)
        self.assertNotIn("  ", result)

    def test_truncates_with_ellipsis(self):
        content = "<p>" + "很长的中文内容" * 50 + "</p>"
        result = smart_excerpt(content, 30)
        self.assertTrue(len(result) <= 33)  # 30 + 省略号
        self.assertTrue(result.endswith("…") or result.endswith("..."))


class LegacyHighlightTest(TestCase):
    """WordPress 遗留裸 pre 块应被 pygments 高亮"""

    def test_bare_pre_gets_highlighted(self):
        content = '<pre><code class="language-cpp ">int x = 1;</code></pre>'
        new, stats = highlight_legacy_pres(content)
        self.assertIn('class="highlight"', new)
        self.assertIn("<span", new)  # pygments token
        self.assertEqual(stats["highlighted"], 1)

    def test_entities_decoded_before_highlight(self):
        content = '<pre><code class="language-cpp">vector&lt;int&gt; tree;</code></pre>'
        new, stats = highlight_legacy_pres(content)
        # pygments 输出 &lt; 供浏览器显示 < 是正确的单次转义；要防的是双重转义
        self.assertIn("&lt;", new)
        self.assertNotIn("&amp;lt;", new)

    def test_non_pre_content_untouched(self):
        content = "<p>普通段落</p>"
        new, stats = highlight_legacy_pres(content)
        self.assertEqual(new, content)
        self.assertEqual(stats["highlighted"], 0)

    def test_unknown_language_fallback(self):
        content = '<pre><code class="language-notreal">some text</code></pre>'
        new, stats = highlight_legacy_pres(content)
        self.assertIn('class="highlight"', new)
        self.assertEqual(stats["highlighted"], 1)
