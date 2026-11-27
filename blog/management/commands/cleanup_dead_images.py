"""
清理迁移遗留的死图/死视频引用
用法: python manage.py cleanup_dead_images [--dry-run]
"""

from django.core.management.base import BaseCommand

from blog.models import Post
from blog.utils.content_cleanup import cleanup_dead_media


class Command(BaseCommand):
    help = "将 WordPress 迁移遗留的死图/死视频引用统一为低调占位符"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="只报告影响范围，不实际修改",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        total_posts = 0
        total_placeholders = 0
        total_videos = 0

        for post in Post.objects.all():
            new_content, stats = cleanup_dead_media(post.content)
            if stats["placeholders"] == 0 and stats["videos"] == 0:
                continue

            total_posts += 1
            total_placeholders += stats["placeholders"]
            total_videos += stats["videos"]

            if not dry_run:
                post.content = new_content
                post.save()  # save() 自动重新渲染 content_html

            self.stdout.write(
                f"  {'[预览]' if dry_run else '[已清理]'} {post.title}: "
                f"图片 {stats['placeholders']} 视频 {stats['videos']}"
            )

        action = "将影响" if dry_run else "已处理"
        self.stdout.write(
            self.style.SUCCESS(
                f"{action} {total_posts} 篇文章："
                f"图片占位 {total_placeholders} 处，视频占位 {total_videos} 处"
            )
        )
