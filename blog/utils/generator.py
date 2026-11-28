"""
静态站点生成器
将数据库内容渲染为静态 HTML 文件
"""

import itertools
import os
import shutil
from pathlib import Path
from django.conf import settings
from django.template.loader import render_to_string
from django.utils import timezone


def _ignore_missing_on_exc(func, path, exc):
    """rmtree 回调：exFAT 上 AppleDouble(._) 文件会被 macOS 动态物化/回收，
    删除过程中条目可能已不存在，ENOENT 对清理操作等同于成功。"""
    if isinstance(exc, FileNotFoundError):
        return
    raise exc


class StaticSiteGenerator:
    """静态站点生成器"""

    def __init__(self):
        self.output_dir = Path(settings.OUTPUT_DIR)
        self.templates_dir = Path(settings.SITE_TEMPLATES_DIR)
        self.static_src_dir = Path(settings.STATIC_SRC_DIR)
        self.site_config = self._load_site_config()

    def _load_site_config(self):
        """加载站点配置"""
        from ..models import Post, SiteConfig

        # 博客天数：有已发布博文时按最早发布时间自动计算，否则回退到手工配置
        oldest = (
            Post.objects.filter(status="published", published_at__isnull=False)
            .order_by("published_at")
            .values_list("published_at", flat=True)
            .first()
        )
        if oldest:
            days = str((timezone.now().date() - oldest.date()).days)
        else:
            days = SiteConfig.get("site.days", "365")

        return {
            "title": SiteConfig.get("site.title", "我的博客"),
            "description": SiteConfig.get("site.description", ""),
            "author": SiteConfig.get("author.name", ""),
            "url": SiteConfig.get("site.url", ""),
            "email": SiteConfig.get("site.email", ""),
            "days": days,
            "giscus_repo": SiteConfig.get("giscus.repo", ""),
            "giscus_repo_id": SiteConfig.get("giscus.repo_id", ""),
            "giscus_category": SiteConfig.get("giscus.category", ""),
            "giscus_category_id": SiteConfig.get("giscus.category_id", ""),
        }

    def _get_context(self, extra=None, static_prefix="static", url_prefix=""):
        """获取通用模板上下文

        Args:
            extra: 额外的上下文变量
            static_prefix: 静态资源路径前缀 (相对于当前页面)
            url_prefix: URL路径前缀 (用于链接跳转)
        """
        context = {
            "site": self.site_config,
            "static_prefix": static_prefix,
            "url_prefix": url_prefix,
        }
        if extra:
            context.update(extra)
        return context

    def _write_page(self, relative_path, content):
        """写入页面文件"""
        file_path = self.output_dir / relative_path
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")
        print(f"  生成: {relative_path}")

    def _clean_output(self):
        """清理输出目录（保留 .git 和 CNAME）"""
        print("[CLEAN] 清理输出目录...")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        for item in self.output_dir.iterdir():
            if item.name in (".git", "CNAME"):
                continue
            try:
                if item.is_dir():
                    shutil.rmtree(item, onexc=_ignore_missing_on_exc)
                else:
                    item.unlink()
            except FileNotFoundError:
                # exFAT 竞态：条目在扫描后已被系统回收，清理目标已达成
                pass

    def _copy_static(self):
        """复制静态资源到输出目录"""
        print("[STATIC] 复制静态资源...")

        # 复制 static_src 到 output/static
        dest = self.output_dir / "static"
        if dest.exists():
            shutil.rmtree(dest)

        if self.static_src_dir.exists():
            shutil.copytree(self.static_src_dir, dest, ignore=shutil.ignore_patterns("._*", ".DS_Store"))

        # 复制 vendor 资源
        vendor_src = Path(settings.STATICFILES_DIRS[0]) / "vendor"
        vendor_dest = dest / "vendor"
        if vendor_src.exists():
            if vendor_dest.exists():
                shutil.rmtree(vendor_dest)
            shutil.copytree(vendor_src, vendor_dest, ignore=shutil.ignore_patterns("._*", ".DS_Store"))

        print("  静态资源复制完成")


    def _write_gitignore(self):
        """在输出目录写入 .gitignore，防止 macOS AppleDouble 等垃圾文件进入部署仓库"""
        content = "# macOS 元数据垃圾文件\n._*\n.DS_Store\n"
        (self.output_dir / ".gitignore").write_text(content, encoding="utf-8")

    def _generate_feed(self):
        """生成 Atom feed.xml（最近 20 篇已发布博文）"""
        import xml.etree.ElementTree as ET
        from xml.dom import minidom

        from ..models import Post

        print("[FEED] 生成 feed.xml...")
        site_url = self.site_config.get("url", "").rstrip("/")
        if not site_url:
            print("  跳过: 未配置 site.url")
            return

        ns = "http://www.w3.org/2005/Atom"
        ET.register_namespace("", ns)

        feed = ET.Element(f"{{{ns}}}feed")
        ET.SubElement(feed, f"{{{ns}}}title").text = self.site_config["title"]
        ET.SubElement(feed, f"{{{ns}}}id").text = site_url + "/"
        ET.SubElement(feed, f"{{{ns}}}updated").text = timezone.now().isoformat()
        link_self = ET.SubElement(feed, f"{{{ns}}}link")
        link_self.set("rel", "self")
        link_self.set("href", f"{site_url}/feed.xml")
        link_alt = ET.SubElement(feed, f"{{{ns}}}link")
        link_alt.set("rel", "alternate")
        link_alt.set("href", site_url + "/")
        if self.site_config.get("author"):
            author = ET.SubElement(feed, f"{{{ns}}}author")
            ET.SubElement(author, f"{{{ns}}}name").text = self.site_config["author"]

        posts = Post.objects.filter(status="published").order_by("-published_at")[:20]
        for post in posts:
            year = (
                post.published_at.year if post.published_at else post.created_at.year
            )
            post_url = f"{site_url}/posts/{year}/{post.slug}.html"

            entry = ET.SubElement(feed, f"{{{ns}}}entry")
            ET.SubElement(entry, f"{{{ns}}}title").text = post.title
            ET.SubElement(entry, f"{{{ns}}}id").text = post_url
            link = ET.SubElement(entry, f"{{{ns}}}link")
            link.set("href", post_url)
            if post.published_at:
                ET.SubElement(entry, f"{{{ns}}}published").text = (
                    post.published_at.isoformat()
                )
                ET.SubElement(entry, f"{{{ns}}}updated").text = (
                    post.updated_at.isoformat()
                )
            if post.category:
                cat = ET.SubElement(entry, f"{{{ns}}}category")
                cat.set("term", post.category.name)
            content = ET.SubElement(entry, f"{{{ns}}}content")
            content.set("type", "html")
            content.text = post.content_html or ""

        raw = ET.tostring(feed, encoding="unicode")
        pretty = minidom.parseString(raw).toprettyxml(indent="  ")
        pretty = "\n".join(
            line for line in pretty.splitlines() if line.strip()
        )
        self._write_page("feed.xml", pretty)

    def _generate_search_index(self):
        """生成 search-index.json — 纯静态客户端搜索的数据源"""
        import html as html_mod
        import json
        import re

        from ..models import Post

        print("[SEARCH] 生成搜索索引...")

        def strip_html(raw_html):
            text = re.sub(r"<[^>]+>", " ", raw_html or "")
            text = html_mod.unescape(text)
            return re.sub(r"\s+", " ", text).strip()

        posts = Post.objects.filter(status="published").order_by("-published_at")
        index = []
        for post in posts:
            year = (
                post.published_at.year if post.published_at else post.created_at.year
            )
            index.append(
                {
                    "t": post.title,
                    "u": f"posts/{year}/{post.slug}.html",
                    "d": post.published_at.strftime("%Y-%m-%d")
                    if post.published_at
                    else "",
                    "c": post.category.name if post.category else "",
                    "g": [tag.name for tag in post.tags.all()],
                    "x": strip_html(post.content_html),
                }
            )

        payload = json.dumps(index, ensure_ascii=False, separators=(",", ":"))
        self._write_page("search-index.json", payload)

    def _generate_search_page(self):
        """生成搜索页"""
        print("[SEARCH] 生成搜索页...")
        context = self._get_context(
            {"active_page": "search"},
            static_prefix="static",
            url_prefix="",
        )
        html = render_to_string("pages/search.html", context)
        self._write_page("search.html", html)

    def _copy_media(self):
        """复制 media 上传文件到输出目录"""
        media_src = Path(settings.MEDIA_ROOT)
        if not media_src.exists():
            return
        dest = self.output_dir / "media"
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(
            media_src, dest, ignore=shutil.ignore_patterns("._*", ".DS_Store")
        )
        print("[MEDIA] 复制上传文件...")

    def generate_all(self):
        """生成全部静态页面"""
        print("[START] 开始生成静态站点...")

        self._clean_output()
        self._copy_static()
        self._write_gitignore()
        self._copy_media()

        self._generate_index()
        self._generate_posts()
        self._generate_archive()
        self._generate_tags()
        self._generate_categories()  # 恢复分类页生成
        self._generate_moments()
        self._generate_friends()
        self._generate_about()
        self._generate_feed()
        self._generate_search_index()
        self._generate_search_page()

        print("[DONE] 静态站点生成完成！")

    def _generate_index(self):
        """生成首页"""
        from ..models import Post, Category, Tag, Moment

        print("[PAGE] 生成首页...")
        published_posts = Post.objects.filter(status="published").order_by("-is_pinned", "-published_at")
        posts = published_posts[:10]
        categories = Category.objects.all()
        tags = Tag.objects.all()
        moments = Moment.objects.all().order_by("-created_at")[:5]

        context = self._get_context(
            {
                "posts": posts,
                "categories": categories,
                "tags": tags,
                "moments": moments,
                "post_count": published_posts.count(),
                "category_count": categories.count(),
                "tag_count": tags.count(),
                "active_page": "home",
            },
            static_prefix="static",
            url_prefix="",
        )

        html = render_to_string("pages/index.html", context)
        self._write_page("index.html", html)

    def _generate_posts(self):
        """生成博文列表页和所有博文详情页"""
        from ..models import Post

        print("[POSTS] 生成博文页面...")
        list_posts = list(
            Post.objects.filter(status="published").order_by("-is_pinned", "-published_at")
        )
        chronological_posts = list(
            Post.objects.filter(status="published").order_by("-published_at")
        )

        # 先生成博文列表页 (output/posts.html)
        list_context = self._get_context(
            {"posts": list_posts, "active_page": "posts"},
            static_prefix="static",
            url_prefix="",
        )
        list_html = render_to_string("pages/posts.html", list_context)
        self._write_page("posts.html", list_html)

        for i, post in enumerate(chronological_posts):
            prev_post = chronological_posts[i - 1] if i > 0 else None
            next_post = chronological_posts[i + 1] if i < len(chronological_posts) - 1 else None

            year = post.published_at.year if post.published_at else post.created_at.year

            # 计算相对路径前缀: posts/2026/slug.html 需要回到根目录
            static_prefix = "../../static"  # 从 posts/2026/ 回到 static
            url_prefix = "../../"  # 从 posts/2026/ 回到根目录 (含尾部斜杠)
            post_absolute_url = (
                f"{self.site_config['url'].rstrip('/')}/posts/{year}/{post.slug}.html"
                if self.site_config.get("url")
                else f"{url_prefix}posts/{year}/{post.slug}.html"
            )
            # 将内容中的 /media/ 引用重写为相对路径（静态输出无 /media/ 前缀）
            content_html = (post.content_html or "").replace(
                'src="/media/', f'src="{url_prefix}media/'
            )

            context = self._get_context(
                {
                    "post": post,
                    "prev_post": prev_post,
                    "next_post": next_post,
                    "post_absolute_url": post_absolute_url,
                    "post_content_html": content_html,
                    "active_page": "posts",
                },
                static_prefix=static_prefix,
                url_prefix=url_prefix,
            )

            html = render_to_string("pages/post.html", context)
            path = f"posts/{year}/{post.slug}.html"
            self._write_page(path, html)

    def _generate_archive(self):
        """生成归档页"""
        from ..models import Post

        print("[ARCHIVE] 生成归档页...")
        posts = Post.objects.filter(status="published").order_by("-published_at")

        # 按年份分组
        year_groups = []
        for year, year_posts in itertools.groupby(
            posts, key=lambda p: p.published_at.year
        ):
            year_groups.append({"year": year, "posts": list(year_posts)})

        context = self._get_context(
            {
                "year_groups": year_groups,
                "total_count": posts.count(),
                "active_page": "archive",
            },
            static_prefix="static",
            url_prefix="",  # 首页在根目录，无需前缀
        )
        html = render_to_string("pages/archive.html", context)
        self._write_page("archive.html", html)

    def _generate_tags(self):
        """生成标签页"""
        from ..models import Tag, Post

        print("[TAGS] 生成标签页...")

        # 生成标签列表页
        tags = Tag.objects.all()
        context = self._get_context(
            {"tags": tags, "active_page": "tags"},
            static_prefix="../static",  # 从 tags/ 回到 static/
            url_prefix="../",  # 从 tags/ 回到根目录
        )
        html = render_to_string("pages/tags.html", context)
        self._write_page("tags/index.html", html)

        # 生成每个标签页
        for tag in tags:
            posts = Post.objects.filter(status="published", tags=tag).order_by("-is_pinned", "-published_at")
            context = self._get_context(
                {"tag": tag, "posts": posts, "active_page": "tags"},
                static_prefix="../static",  # 从 tags/ 回到 static
                url_prefix="../",  # 从 tags/ 回到根目录 (含尾部斜杠)
            )
            html = render_to_string("pages/tag.html", context)
            self._write_page(f"tags/{tag.slug}.html", html)

    def _generate_categories(self):
        """生成分类页"""
        from ..models import Category, Post

        print("[CATEGORIES] 生成分类页...")

        for cat in Category.objects.all():
            posts = Post.objects.filter(status="published", category=cat).order_by("-is_pinned", "-published_at")
            context = self._get_context(
                {"category": cat, "posts": posts, "active_page": "posts"},
                static_prefix="../static",  # 从 categories/ 回到 static
                url_prefix="../",  # 从 categories/ 回到根目录 (含尾部斜杠)
            )
            html = render_to_string("pages/category.html", context)
            self._write_page(f"categories/{cat.slug}.html", html)

    def _generate_moments(self):
        """生成说说页"""
        from ..models import Moment

        print("[MOMENTS] 生成说说页...")
        moments = Moment.objects.all().order_by("-created_at")

        context = self._get_context(
            {"moments": moments, "active_page": "moments"},
            static_prefix="static",
            url_prefix="",
        )
        html = render_to_string("pages/moments.html", context)
        self._write_page("moments.html", html)

    def _generate_friends(self):
        """生成友链页"""
        from ..models import FriendLink

        print("[FRIENDS] 生成友链页...")
        links = FriendLink.objects.filter(is_active=True).order_by("order", "name")

        context = self._get_context(
            {"links": links, "active_page": "friends"},
            static_prefix="static",
            url_prefix="",
        )
        html = render_to_string("pages/friends.html", context)
        self._write_page("friends.html", html)

    def _generate_about(self):
        """生成关于页"""
        from ..models import SiteConfig, Post, Moment, FriendLink

        print("[ABOUT] 生成关于页...")
        from blog.utils import render_markdown

        about_content = render_markdown(SiteConfig.get("about.content", ""))
        posts = Post.objects.filter(status="published")
        moments = Moment.objects.all()
        links = FriendLink.objects.filter(is_active=True)

        context = self._get_context(
            {
                "about_content": about_content,
                "posts": posts,
                "moments": moments,
                "links": links,
                "active_page": "about",
            },
            static_prefix="static",
            url_prefix="",
        )
        html = render_to_string("pages/about.html", context)
        self._write_page("about.html", html)
