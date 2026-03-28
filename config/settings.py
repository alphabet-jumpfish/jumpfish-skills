from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "django-insecure-replace-me-in-production"
DEBUG = True
ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "dashboard",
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

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_PASSWORD_VALIDATORS = []

LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "Asia/Shanghai"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]

SKILL_SCAN_ROOTS = [
    BASE_DIR / "skills",
    BASE_DIR / ".agents" / "skills",
    Path.home() / ".codex" / "skills",
]

TOOL_CANDIDATES = [
    {"name": "codex", "command": "codex"},
    {"name": "claude-code", "command": "claude-code"},
    {"name": "copilot", "command": "copilot"},
    {"name": "openclaw", "command": "openclaw"},
]

TOOL_SKILL_ROOTS = [
    {"name": "codex", "roots": [Path.home() / ".codex" / "skills"]},
    {"name": "claude-code", "roots": [Path.home() / ".claude" / "skills"]},
    {"name": "copilot", "roots": [Path.home() / ".config" / "copilot" / "skills"]},
    {"name": "openclaw", "roots": [Path.home() / ".config" / "openclaw" / "skills"]},
]

CURATED_SKILL_SCAN_ROOTS = [
    Path.home() / ".codex" / "vendor_imports" / "skills" / "skills",
]

SKILL_INSTALL_ROOT = Path.home() / ".codex" / "skills"

PROMPT_SCAN_ROOTS = [
    BASE_DIR / "prompts",
    Path.home() / ".codex" / "prompts",
    Path.home() / ".claude" / "prompts",
]

GIT_REPO_ROOT = BASE_DIR
# GIT扫描仓库目录
LOCAL_GIT_SCAN_ROOTS = [
    Path.home() / "namespace",
]
LOCAL_GIT_SCAN_MAX_DEPTH = 4

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
