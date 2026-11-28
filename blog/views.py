import json

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.management import call_command
from django.http import HttpRequest, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from blog.models import Category, Tag
from blog.utils import render_markdown
from blog.utils.generator import StaticSiteGenerator

MAX_PREVIEW_LENGTH = 100_000


def index(request):
    """本地端入口页 - 跳转到 Admin 后台"""
    return render(request, "portal.html")


@require_POST
@staff_member_required
def generate_static_site(request: HttpRequest):
    """从后台控制台手动生成静态站点"""
    try:
        StaticSiteGenerator().generate_all()
        messages.success(request, "静态页面生成成功！")
    except Exception as e:
        messages.error(request, f"静态页面生成失败: {str(e)}")
    return redirect("admin:index")


@require_POST
@staff_member_required
def publish_static_site(request: HttpRequest):
    """从后台控制台生成静态站点并推送到 GitHub Pages"""
    try:
        StaticSiteGenerator().generate_all()
    except Exception as e:
        messages.error(request, f"静态页面生成失败，未执行推送: {str(e)}")
        return redirect("admin:index")

    from io import StringIO

    out = StringIO()
    try:
        call_command("push", stdout=out)
        output = out.getvalue().strip()
        detail = output.splitlines()[-1] if output else "无变更"
        messages.success(request, f"生成并发布完成: {detail}")
    except Exception as e:
        messages.warning(request, f"已生成，但推送失败: {str(e)}（可稍后重试）")
    return redirect("admin:index")


@require_POST
@staff_member_required
def markdown_preview(request: HttpRequest) -> JsonResponse:
    """Markdown 预览 API — 接收 Markdown 文本，返回渲染后的 HTML"""
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, ValueError):
        data = {}

    content = data.get("content", "")
    if len(content) > MAX_PREVIEW_LENGTH:
        return JsonResponse(
            {"html": "<p>内容过长，预览已限制</p>"},
            status=400,
        )
    html = render_markdown(content)
    return JsonResponse({"html": html})


@require_POST
@staff_member_required
def category_quick_create(request: HttpRequest) -> JsonResponse:
    """Category 快速创建 API — 在文章编辑页内联创建分类"""
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, ValueError):
        data = {}

    name = data.get("name", "").strip()
    if not name:
        return JsonResponse({"success": False, "error": "分类名称不能为空"})

    if Category.objects.filter(name=name).exists():
        return JsonResponse({"success": False, "error": "该分类已存在"})

    description = data.get("description", "").strip()
    category = Category.objects.create(name=name, description=description)
    return JsonResponse({
        "success": True,
        "category": {
            "id": category.pk,
            "name": category.name,
            "slug": category.slug,
        },
    })


@require_GET
@staff_member_required
def tag_search(request: HttpRequest) -> JsonResponse:
    """Tag 搜索 API — 支持 autocomplete"""
    query = request.GET.get("q", "").strip()
    tags = Tag.objects.all()
    if query:
        tags = tags.filter(name__icontains=query)

    tags = tags[:20]
    results = [
        {"id": tag.pk, "name": tag.name, "slug": tag.slug, "post_count": tag.post_count}
        for tag in tags
    ]
    return JsonResponse({"tags": results})


@require_POST
@staff_member_required
def tag_quick_create(request: HttpRequest) -> JsonResponse:
    """Tag 快速创建 API — 在文章编辑页内联创建标签"""
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, ValueError):
        data = {}

    name = data.get("name", "").strip()
    if not name:
        return JsonResponse({"success": False, "error": "标签名称不能为空"})

    if Tag.objects.filter(name=name).exists():
        return JsonResponse({"success": False, "error": "该标签已存在"})

    tag = Tag.objects.create(name=name)
    return JsonResponse({
        "success": True,
        "tag": {
            "id": tag.pk,
            "name": tag.name,
            "slug": tag.slug,
        },
    })

ALLOWED_IMAGE_TYPES = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/gif": ".gif",
    "image/webp": ".webp",
}
MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10MB


@require_POST
@staff_member_required
def upload_image(request: HttpRequest) -> JsonResponse:
    """图片上传 API — 接收 EasyMDE 编辑器上传的图片，保存到 media/uploads/"""
    f = request.FILES.get("image")
    if not f:
        return JsonResponse({"error": "未接收到文件"}, status=400)

    ext = ALLOWED_IMAGE_TYPES.get(f.content_type or "")
    if not ext:
        return JsonResponse({"error": "仅支持 PNG/JPEG/GIF/WebP 图片"}, status=400)

    if f.size > MAX_IMAGE_SIZE:
        return JsonResponse({"error": "图片不能超过 10MB"}, status=400)

    # 用 Pillow 验证图片真实性（content_type 可伪造）
    try:
        from PIL import Image
        Image.open(f).verify()
        f.seek(0)
    except Exception:
        return JsonResponse({"error": "文件不是有效的图片"}, status=400)

    # 文件名清洗：时间戳 + slugify 原文件名
    from pathlib import Path as _Path
    from slugify import slugify

    stem = slugify(_Path(f.name).stem) or "image"
    now = timezone.now()
    filename = f"{int(now.timestamp() * 1000)}-{stem}{ext}"
    path = f"uploads/{now:%Y/%m}/{filename}"

    from django.conf import settings
    from django.core.files.storage import default_storage

    saved_path = default_storage.save(path, f)
    url = f"{settings.MEDIA_URL}{saved_path}"
    return JsonResponse({"data": {"filePath": url}})

