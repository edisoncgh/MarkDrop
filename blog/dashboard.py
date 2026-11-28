"""django-unfold 后台控制台数据"""

from .models import Category, FriendLink, Moment, Post, SiteConfig, Tag


def dashboard_callback(request, context):
    """为自定义 admin 首页提供真实内容统计"""
    posts = Post.objects.all()
    context.update(
        {
            "dashboard_stats": {
                "published_posts": posts.filter(status="published").count(),
                "draft_posts": posts.filter(status="draft").count(),
                "pinned_posts": posts.filter(is_pinned=True).count(),
                "moments": Moment.objects.count(),
                "categories": Category.objects.count(),
                "tags": Tag.objects.count(),
                "friendlinks": FriendLink.objects.count(),
                "site_configs": SiteConfig.objects.count(),
            },
            "recent_posts": posts.order_by("-updated_at")[:5],
        }
    )
    return context
