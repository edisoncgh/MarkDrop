"""博客模板辅助过滤器"""

import html
import re

from django import template
from django.utils.html import strip_tags

register = template.Library()

PRE_RE = re.compile(r"<pre[^>]*>.*?</pre>", re.S)
TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")


@register.filter
def smart_excerpt(content: str, length: int = 120) -> str:
    """生成干净的纯文本摘录：去代码块 → 去标签 → 解码实体 → 压缩空白 → 截断"""
    if not content:
        return ""
    text = PRE_RE.sub(" ", content)  # 代码块整体移除
    text = TAG_RE.sub(" ", text)  # 去所有标签
    text = html.unescape(text)  # 解码 &lt; &amp; 等实体
    text = WS_RE.sub(" ", text).strip()  # 压缩空白
    if len(text) <= length:
        return text
    return text[:length].rstrip() + "…"
