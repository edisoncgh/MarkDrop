"""
Django settings for edgp project.
"""

import os
from pathlib import Path

from django.templatetags.static import static
from django.urls import reverse_lazy

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = "django-insecure-change-this-in-production-key-here"

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = ["*"]

# Application definition
INSTALLED_APPS = [
    "unfold",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "blog",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "edgp.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [
            BASE_DIR / "local_templates",   # 本地端模板优先 (入口页)
            BASE_DIR / "site_templates",    # 静态站点模板 (生成用)
        ],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "edgp.wsgi.application"

# Database
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Internationalization
LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "Asia/Shanghai"
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = "/static/"
STATICFILES_DIRS = [
    BASE_DIR / "static",
    BASE_DIR / "static_src",
]
STATIC_ROOT = BASE_DIR / "staticfiles"

# Media files
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# Default primary key field type
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Custom settings for EDGP

def _load_dotenv():
    """加载项目根目录 .env 文件到环境变量（不覆盖已有环境变量）"""
    env_file = BASE_DIR / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip("'\"")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv()

OUTPUT_DIR = Path(os.environ.get("EDGP_OUTPUT_DIR", str(BASE_DIR / "output")))
LOCAL_TEMPLATES_DIR = BASE_DIR / "local_templates"  # 本地端模板
SITE_TEMPLATES_DIR = BASE_DIR / "site_templates"     # 静态站点模板
STATIC_SRC_DIR = BASE_DIR / "static_src"

# django-unfold 配置
UNFOLD = {
    "SITE_TITLE": "EDGP 博客管理",
    "SITE_HEADER": "EDGP 博客管理",
    "SITE_SUBHEADER": "本地静态博客工作台",
    "SITE_URL": "/",
    "SITE_SYMBOL": "edit_note",
    "SHOW_HISTORY": False,
    "SHOW_VIEW_ON_SITE": False,
    "DASHBOARD_CALLBACK": "blog.dashboard.dashboard_callback",
    "STYLES": [
        lambda request: static("css/admin-dashboard.css"),
    ],
    "COMMAND": {
        "search_models": True,
        "show_history": False,
    },
    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": False,
        "navigation": [
            {
                "title": "内容",
                "separator": False,
                "items": [
                    {
                        "title": "控制台",
                        "icon": "dashboard",
                        "link": reverse_lazy("admin:index"),
                    },
                    {
                        "title": "博文",
                        "icon": "article",
                        "link": reverse_lazy("admin:blog_post_changelist"),
                    },
                    {
                        "title": "说说",
                        "icon": "chat_bubble",
                        "link": reverse_lazy("admin:blog_moment_changelist"),
                    },
                ],
            },
            {
                "title": "组织",
                "separator": True,
                "collapsible": True,
                "items": [
                    {
                        "title": "分类",
                        "icon": "category",
                        "link": reverse_lazy("admin:blog_category_changelist"),
                    },
                    {
                        "title": "标签",
                        "icon": "sell",
                        "link": reverse_lazy("admin:blog_tag_changelist"),
                    },
                    {
                        "title": "友链",
                        "icon": "link",
                        "link": reverse_lazy("admin:blog_friendlink_changelist"),
                    },
                    {
                        "title": "站点配置",
                        "icon": "settings",
                        "link": reverse_lazy("admin:blog_siteconfig_changelist"),
                    },
                ],
            },
            {
                "title": "账户",
                "separator": True,
                "collapsible": True,
                "items": [
                    {
                        "title": "用户",
                        "icon": "people",
                        "link": reverse_lazy("admin:auth_user_changelist"),
                    },
                ],
            },
        ],
    },
}
