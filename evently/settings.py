from pathlib import Path
from decouple import config
import os
from workers import env


for k in ["SECRET_KEY", "CF_TEST_PASSWORD"]:
    v = getattr(env, k, None)
    if v:
        os.environ[k] = str(v)


for k in """DB_NAME DB_USER DB_PASSWORD DB_HOST EMAIL_HOST_USER EMAIL_HOST_PASSWORD
INFURA_API_KEY WALLET_ADDRESS WALLET_PRIVATE_KEY CLOUDINARY_CLOUD_NAME
CLOUDINARY_API_KEY CLOUDINARY_API_SECRET R2_ACCOUNT_ID R2_ACCESS_KEY_ID
R2_SECRET_ACCESS_KEY RESEND_API_KEY GOOGLE_CLIENT_ID""".split():
    os.environ.setdefault(k, "dummy")

os.environ.setdefault("DB_PORT", "5432")
os.environ.setdefault("DEBUG", "False")
os.environ.setdefault("DEFAULT_FROM_EMAIL", "test@example.com")
os.environ.setdefault("SITE_URL", "https://example.com")

os.environ.setdefault("TURNSTILE_SITE_KEY", "1x00000000000000000000AA")
os.environ.setdefault("TURNSTILE_SECRET_KEY", "1x0000000000000000000000000000000AA")


BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = config('SECRET_KEY')
DEBUG = config('DEBUG', cast=bool)
ALLOWED_HOSTS = [
    ".onrender.com",
    ".vercel.app", 
    "ukonangapi.lol", 
    "www.ukonangapi.lol",
    "localhost",
    "127.0.0.1",
    "192.168.100.8",
]

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.sitemaps',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Evently apps
    'accounts',
    'events',
    'search',
    'feedback',
    'flagging',
    'analytics',
    'core',
    'blockchain',
    #Budget planner apps
    'import_export',
    'plan',
    'food',
    'activities',
    'eventful',
    'punguza',
    'students',
    'wangapi',
    'notifications',
    'recipes',
    'thrift',
    'december',
    'gifts',
    'emailsetup',
    
]   

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    "plan.middleware.OldDomainRedirectMiddleware",
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'notifications.middleware.TagAdminMessagesMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',   
]

ROOT_URLCONF = 'evently.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'notifications.context_processors.nav_notifications',
                'gifts.context_processors.gifts_flag',
            ],
        },
    },
]

WSGI_APPLICATION = 'evently.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': config('DB_NAME'),
        'USER': config('DB_USER'),
        'PASSWORD': config('DB_PASSWORD'),
        'HOST': config('DB_HOST'),
        'PORT': config('DB_PORT', default = '5432'),
        'OPTIONS': {
            'sslmode': 'require',
        },
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Africa/Nairobi'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'


R2_ENDPOINT = f"https://{config('R2_ACCOUNT_ID')}.r2.cloudflarestorage.com"
R2_COMMON = {
    "access_key": config("R2_ACCESS_KEY_ID"),
    "secret_key": config("R2_SECRET_ACCESS_KEY"),
    "endpoint_url": R2_ENDPOINT,
    "region_name": "auto",
    "file_overwrite": False,
}

STORAGES = {
    "default": {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            **R2_COMMON,
            "bucket_name": "ukonangapi-media",
            "custom_domain": "media.ukonangapi.lol",
            "querystring_auth": False,
            "object_parameters": {"CacheControl": "public, max-age=31536000"},
        },
    },
    "private": {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            **R2_COMMON,
            "bucket_name": "ukonangapi-private",
            "querystring_auth": True,
            "querystring_expire": 300,
        },
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}

MEDIA_ROOT = BASE_DIR / 'media'


DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

AUTH_USER_MODEL = 'accounts.User'


#DEDICATED SECTIONNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNN

GIFTS_ENABLED = os.environ.get("GIFTS_ENABLED", "false").lower() == "true"
GIFTS_SOURCE = os.environ.get("GIFTS_SOURCE", "mock")         
GIFTS_CACHE_SECONDS = int(os.environ.get("GIFTS_CACHE_SECONDS", "300"))
GIFTS_STORE_PUBLIC_URL = os.environ.get("GIFTS_STORE_PUBLIC_URL", "https://www.purpink.co.ke")

SHOPIFY_STORE_DOMAIN = os.environ.get("SHOPIFY_STORE_DOMAIN", "")        
SHOPIFY_STOREFRONT_TOKEN = os.environ.get("SHOPIFY_STOREFRONT_TOKEN", "")
SHOPIFY_API_VERSION = os.environ.get("SHOPIFY_API_VERSION", "2026-04")

#DEDICATED SECTIONNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNN


LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/accounts/login/'


RESEND_API_KEY = config("RESEND_API_KEY", default="")
if RESEND_API_KEY:
    EMAIL_BACKEND = "anymail.backends.resend.EmailBackend"
    ANYMAIL = {"RESEND_API_KEY": RESEND_API_KEY}
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL", default="UkoNaNgapi <noreply@ukonangapi.lol>")
SERVER_EMAIL = DEFAULT_FROM_EMAIL
SITE_URL = config("SITE_URL", default="http://127.0.0.1:8000")   
PASSWORD_RESET_TIMEOUT = 60 * 60   

AUTHENTICATION_BACKENDS = [
    "emailsetup.backends.ConfirmedEmailBackend",   
]

GOOGLE_CLIENT_ID = config("GOOGLE_CLIENT_ID", default="")

if DEBUG:
    TURNSTILE_SITE_KEY = config('TURNSTILE_SITE_KEY', default='1x00000000000000000000AA')
    TURNSTILE_SECRET_KEY = config('TURNSTILE_SECRET_KEY', default='1x0000000000000000000000000000000AA')
else:
    TURNSTILE_SITE_KEY = config('TURNSTILE_SITE_KEY')      
    TURNSTILE_SECRET_KEY = config('TURNSTILE_SECRET_KEY')

SECURE_CROSS_ORIGIN_OPENER_POLICY = 'same-origin-allow-popups'

INFURA_API_KEY = config('INFURA_API_KEY')
WALLET_ADDRESS = config('WALLET_ADDRESS')
# WALLET_PRIVATE_KEY = config('WALLET_PRIVATE_KEY')

if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 3600          # raise to 31536000 once everything works
    SECURE_HSTS_INCLUDE_SUBDOMAINS = False

CSRF_TRUSTED_ORIGINS = [
    'https://*.onrender.com',
    "https://*.vercel.app", 
    "https://ukonangapi.lol", 
    "https://www.ukonangapi.lol",
    ]
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')


DATABASES = {"default": {
    "ENGINE": "django.db.backends.postgresql",
    "HOST": "placeholder", "PORT": 5432, "NAME": "placeholder",
    "USER": "placeholder", "PASSWORD": "placeholder",
    "OPTIONS": {"sslmode": "disable"},
    "CONN_MAX_AGE": 0,
}}

ALLOWED_HOSTS = [".workers.dev"]
CSRF_TRUSTED_ORIGINS = ["https://*.workers.dev"]
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "cf_public" / "static"
STORAGES["staticfiles"] = {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}
MIDDLEWARE.remove("whitenoise.middleware.WhiteNoiseMiddleware")
MIDDLEWARE.insert(0, "evently.gate.TestGate")
MIDDLEWARE.insert(1, "evently.gate.HyperdriveSetup")

DATABASES["default"]["ENGINE"] = "django_pg8000"
DATABASES["default"]["OPTIONS"] = {"ssl_context": False}  # Hyperdrive handles TLS

USE_I18N = False

STORAGES["default"] = {
    "BACKEND": "django.core.files.storage.FileSystemStorage",
    "OPTIONS": {"location": "/tmp/media", "base_url": "https://media.ukonangapi.lol/"},
}
STORAGES["private"] = {
    "BACKEND": "django.core.files.storage.FileSystemStorage",
    "OPTIONS": {"location": "/tmp/private", "base_url": "/private/"},
}