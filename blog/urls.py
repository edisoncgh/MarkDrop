from django.urls import path
from . import views

app_name = "blog"

urlpatterns = [
    path("", views.index, name="index"),
    path("admin-actions/generate/", views.generate_static_site, name="generate_static_site"),
    path("admin-actions/publish/", views.publish_static_site, name="publish_static_site"),
    path("api/markdown-preview/", views.markdown_preview, name="markdown_preview"),
    path("api/upload-image/", views.upload_image, name="upload_image"),
    path("api/category-quick-create/", views.category_quick_create, name="category_quick_create"),
    path("api/tag-search/", views.tag_search, name="tag_search"),
    path("api/tag-quick-create/", views.tag_quick_create, name="tag_quick_create"),
]
