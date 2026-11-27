"""
迁移遗留死图/死视频引用清理
将 WordPress 迁移产生的占位符与 figure 残骸统一为低调的 .img-missing 占位符
"""

import re

# 标准占位格式：<p><strong>[图片缺失]</strong> 原图：<a href="URL">URL</a></p>
# 可选跟随 figcaption/figure 残骸
PLACEHOLDER_RE = re.compile(
    r'<p><strong>\[图片缺失\]</strong> 原图：<a href="(?P<url>[^"]+)">[^<]*</a></p>'
    r'(?:\s*<figcaption>(?P<caption>[^<]*)</figcaption>\s*</figure>)?'
)

VIDEO_FIGURE_RE = re.compile(
    r'<figure[^>]*>\s*<video[^>]*src="(?P<url>https?://www\.edisoncgh\.com/wp-content/[^"]+)"[^>]*>\s*</video>\s*</figure>'
)


def _make_placeholder(url: str, kind: str = "图片", caption: str = "") -> str:
    caption_html = f"：{caption}" if caption else ""
    return (
        f'<p class="img-missing">[{kind}缺失{caption_html}] '
        f'<a href="{url}" rel="nofollow">原{kind}链接（已失效）</a></p>'
    )


def cleanup_dead_media(content: str) -> tuple:
    """清理内容中的死图/死视频引用

    Returns:
        (new_content, stats): stats 含 placeholders/videos 计数
    """
    stats = {"placeholders": 0, "videos": 0}
    if not content:
        return content, stats

    def _sub_placeholder(m):
        stats["placeholders"] += 1
        caption = (m.group("caption") or "").strip()
        return _make_placeholder(m.group("url"), "图片", caption)

    def _sub_video(m):
        stats["videos"] += 1
        return _make_placeholder(m.group("url"), "视频")

    new = PLACEHOLDER_RE.sub(_sub_placeholder, content)
    new = VIDEO_FIGURE_RE.sub(_sub_video, new)
    return new, stats
