from django.contrib import admin
from django.contrib import messages
from django.core.management import call_command
from django.utils.html import format_html
from unfold.admin import ModelAdmin
from unfold.decorators import action

from .models import Post, Category, Tag, Moment, FriendLink, SiteConfig
from .utils.generator import StaticSiteGenerator


def regenerate_static(modeladmin, request, queryset):
    """重新生成静态页面"""
    try:
        generator = StaticSiteGenerator()
        generator.generate_all()
        messages.success(request, '静态页面生成成功！')
    except Exception as e:
        messages.error(request, f'生成失败: {str(e)}')


regenerate_static.short_description = '重新生成静态页面'


def publish_posts(modeladmin, request, queryset):
    """批量发布文章"""
    count = queryset.filter(status='draft').update(status='published')
    messages.success(request, f'已发布 {count} 篇文章')


publish_posts.short_description = '发布选中的文章'


def unpublish_posts(modeladmin, request, queryset):
    """批量取消发布"""
    count = queryset.filter(status='published').update(status='draft')
    messages.success(request, f'已将 {count} 篇文章设为草稿')


unpublish_posts.short_description = '将选中的文章设为草稿'


class StaticPublishingAdminMixin:
    """为内容模型提供保存后生成/发布能力"""

    actions = [regenerate_static]
    actions_submit_line = ["save_and_generate_static", "save_and_publish_static"]

    def changeform_view(self, request, object_id=None, form_url="", extra_context=None):
        """Unfold 默认只在编辑已有对象时显示 submit line actions；这里让新增页也显示。"""
        extra_context = extra_context or {}
        if object_id is None:
            extra_context.setdefault(
                "actions_submit_line", self.get_actions_submit_line(request, 0)
            )
        return super().changeform_view(request, object_id, form_url, extra_context)

    def response_add(self, request, obj, post_url_continue=None):
        self._handle_static_save_action(request)
        return super().response_add(request, obj, post_url_continue)

    def response_change(self, request, obj):
        self._handle_static_save_action(request)
        return super().response_change(request, obj)

    def _submit_action_key(self, action_name):
        return f"{self.model._meta.app_label}_{self.model._meta.model_name}_{action_name}"

    def _handle_static_save_action(self, request):
        publish_keys = {
            "_save_and_publish",
            self._submit_action_key("save_and_publish_static"),
        }
        generate_keys = {
            "_save_and_generate",
            self._submit_action_key("save_and_generate_static"),
        }
        if any(key in request.POST for key in publish_keys):
            self._save_generate_push(request)
        elif any(key in request.POST for key in generate_keys):
            self._try_generate(request)

    @action(description="保存并生成静态页面", icon="build")
    def save_and_generate_static(self, request, obj):
        """按钮仅触发表单提交；生成在 response_add/response_change 中执行，确保 M2M 已保存。"""

    @action(description="保存并发布上线", icon="publish")
    def save_and_publish_static(self, request, obj):
        """按钮仅触发表单提交；发布在 response_add/response_change 中执行，确保 M2M 已保存。"""

    def _try_generate(self, request):
        try:
            generator = StaticSiteGenerator()
            generator.generate_all()
            messages.success(request, '内容已保存，静态页面生成成功！')
        except Exception as e:
            messages.warning(request, f'内容已保存，但静态页面生成失败: {str(e)}')

    def _try_push(self, request):
        from io import StringIO

        out = StringIO()
        try:
            call_command("push", stdout=out)
            messages.success(request, f'推送完成: {out.getvalue().strip().splitlines()[-1] if out.getvalue().strip() else "无变更"}')
        except Exception as e:
            messages.warning(request, f'已生成，但推送失败: {str(e)}（可稍后手动 python manage.py push）')

    def _save_generate_push(self, request):
        self._try_generate(request)
        self._try_push(request)


@admin.register(Category)
class CategoryAdmin(StaticPublishingAdminMixin, ModelAdmin):
    list_display = ["name", "slug", "order", "post_count"]
    list_editable = ["order"]
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ["name"]

    def post_count(self, obj):
        return obj.post_count

    post_count.short_description = "文章数"


@admin.register(Tag)
class TagAdmin(StaticPublishingAdminMixin, ModelAdmin):
    list_display = ["name", "slug", "post_count"]
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ["name"]

    def post_count(self, obj):
        return obj.post_count

    post_count.short_description = "文章数"


@admin.register(Post)
class PostAdmin(StaticPublishingAdminMixin, ModelAdmin):
    list_display = ["title", "is_pinned", "category", "status_colored", "published_at", "tag_list"]
    list_filter = ["status", "is_pinned", "category", "tags", "created_at"]
    list_editable = ["category"]
    search_fields = ["title", "content"]
    filter_horizontal = []  # 使用自定义 tag-input 组件替代
    date_hierarchy = "published_at"

    fieldsets = (
        ("基本信息", {"fields": ("title", "status", "is_pinned", "category", "tags")}),
        ("内容", {"fields": ("content", "cover_image")}),
        ("时间", {"fields": ("published_at",), "classes": ("collapse",)}),
    )

    def status_colored(self, obj):
        if obj.status == 'published':
            return format_html('<span style="color:#67c23a; font-weight:bold; white-space:nowrap;">已发布</span>')
        return format_html('<span style="color:#909399; white-space:nowrap;">草稿</span>')
    status_colored.short_description = '状态'

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        formfield = super().formfield_for_foreignkey(db_field, request, **kwargs)
        if db_field.name == "category" and formfield:
            formfield.empty_label = "未分类"
        return formfield

    class Media:
        css = {
            'all': (
                '/static/vendor/easymde/easymde.min.css',
                '/static/css/admin-post.css',
            )
        }
        js = (
            '/static/vendor/easymde/easymde.min.js',
            '/static/js/admin-post.js',
            '/static/js/admin-category-inline.js',
            '/static/js/admin-tag-input.js',
            '/static/js/admin-status-toggle.js',
        )

    actions = [regenerate_static, publish_posts, unpublish_posts]


@admin.register(Moment)
class MomentAdmin(StaticPublishingAdminMixin, ModelAdmin):
    list_display = ['id', 'content_preview', 'created_at']
    list_filter = ['created_at']

    def content_preview(self, obj):
        return obj.content[:100] + '...' if len(obj.content) > 100 else obj.content
    content_preview.short_description = '内容预览'


@admin.register(FriendLink)
class FriendLinkAdmin(StaticPublishingAdminMixin, ModelAdmin):
    list_display = ['name', 'url', 'order', 'is_active', 'avatar_preview']
    list_editable = ['order', 'is_active']
    search_fields = ['name', 'url']

    def avatar_preview(self, obj):
        if obj.avatar:
            return format_html('<img src="{}" width="40" height="40" style="border-radius:50%;">', obj.avatar)
        return '-'
    avatar_preview.short_description = '头像'


@admin.register(SiteConfig)
class SiteConfigAdmin(StaticPublishingAdminMixin, ModelAdmin):
    list_display = ['key', 'value_preview', 'description']
    search_fields = ['key', 'description']

    def value_preview(self, obj):
        return obj.value[:50] + '...' if len(obj.value) > 50 else obj.value
    value_preview.short_description = '值'
