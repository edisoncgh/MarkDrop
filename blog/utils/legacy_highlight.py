"""WordPress 遗留裸 <pre><code class="language-X"> 块的 pygments 高亮化"""

import html
import re

from pygments import highlight
from pygments.lexers import get_lexer_by_name, TextLexer
from pygments.formatters import HtmlFormatter

# 匹配 <pre><code class="language-xxx(可能尾随空格/其他类)">代码</code></pre>
BARE_PRE_RE = re.compile(
    r'<pre><code class="language-(?P<lang>\w+)[^"]*">(?P<code>.*?)</code></pre>',
    re.S,
)


def highlight_legacy_pres(content: str) -> tuple:
    """将遗留裸 pre 块替换为 pygments 高亮 HTML

    Returns:
        (new_content, stats): stats 含 highlighted 计数
    """
    stats = {"highlighted": 0}
    if not content:
        return content, stats

    def _sub(m):
        stats["highlighted"] += 1
        lang = m.group("lang")
        code = html.unescape(m.group("code"))  # 先解码实体还原真实代码
        try:
            lexer = get_lexer_by_name(lang, stripall=True)
        except Exception:
            lexer = TextLexer()
        formatter = HtmlFormatter(cssclass="highlight", linenos=False, nowrap=False)
        return highlight(code, lexer, formatter)

    return BARE_PRE_RE.sub(_sub, content), stats
