from pathlib import Path
from django.utils.translation import gettext_lazy as _

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = 'django-insecure-memorycare-assam-ne-india-key-development-safe'

DEBUG = True

ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # MemoryCare Applications
    'accounts.apps.AccountsConfig',
    'patients.apps.PatientsConfig',
    'games.apps.GamesConfig',
    'reminders.apps.RemindersConfig',
    'memories.apps.MemoriesConfig',
    'analytics.apps.AnalyticsConfig',
    'ai_engine.apps.AiEngineConfig',
    'core.apps.CoreConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'core.middleware.PatientLanguagePreferenceMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'memorycare.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.template.context_processors.i18n',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'memorycare.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Custom User Model
AUTH_USER_MODEL = 'accounts.User'

# Authentication URLs
LOGIN_URL = 'accounts:login'
LOGIN_REDIRECT_URL = 'accounts:dashboard_redirect'
LOGOUT_REDIRECT_URL = 'core:home'

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internationalization & Multilingual Setup
import django.conf.locale

EXTRA_LANG_INFO = {
    'as': {
        'bidi': False,
        'name': 'Assamese',
        'name_local': 'অসমীয়া',
    },
    'brx': {
        'bidi': False,
        'name': 'Bodo',
        'name_local': 'बर’',
    },
    'mni': {
        'bidi': False,
        'name': 'Manipuri',
        'name_local': 'মৈতৈলোন্',
    },
    'kha': {
        'bidi': False,
        'name': 'Khasi',
        'name_local': 'Ka Ktien Khasi',
    },
    'lus': {
        'bidi': False,
        'name': 'Mizo',
        'name_local': 'Mizo ṭawng',
    },
}
django.conf.locale.LANG_INFO.update(EXTRA_LANG_INFO)

LANGUAGES = [
    ('en', _('English')),
    ('as', _('Assamese (অসমীয়া)')),
    ('hi', _('Hindi (हिन्दी)')),
    # Structured for North Eastern language expansion
    ('brx', _('Bodo (बर’)')),
    ('mni', _('Manipuri (মৈতৈলোন্)')),
    ('kha', _('Khasi (Ka Ktien Khasi)')),
    ('lus', _('Mizo (Mizo ṭawng)')),
]

LANGUAGE_CODE = 'en'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_L10N = True
USE_TZ = True

LOCALE_PATHS = [
    BASE_DIR / 'locale',
]

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Media files (Patient photos, voice notes, reminiscence albums)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
