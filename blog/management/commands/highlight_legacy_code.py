"""
将 WordPress 迁移遗留的裸 <pre><code class="language-X"> 块 pygments 高亮化
用法: python manage.py highlight_legacy_code [--dry-run]
"""

from django.core.management.base import BaseCommand

from blog.models import Post
from blog.utils.legacy_highlight import highlight_legacy_pres


class Command(BaseCommand):
    help = "遗留裸 pre 代码块批量高亮化"

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="只报告不修改")

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        total_posts = 0
        total_blocks = 0
        for post in Post.objects.all():
            new_content, stats = highlight_legacy_pres(post.content)
            if stats["highlighted"] == 0:
                continue
            total_posts += 1
            total_blocks += stats["highlighted"]
            if not dry_run:
                post.content = new_content
                post.save()  # 自动重新渲染 content_html
            self.stdout.write(f"  {'[预览]' if dry_run else '[已高亮]'} {post.title}: {stats['highlighted']} 块")

        self.stdout.write(self.style.SUCCESS(
            f"{'将影响' if dry_run else '已处理'} {total_posts} 篇，共 {total_blocks} 个代码块"
        ))
