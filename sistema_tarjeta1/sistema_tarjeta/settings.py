import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR.parent / '.env')


SECRET_KEY = os.getenv('SECRET_KEY')

DEBUG = os.getenv('DEBUG', 'False') == 'True'

# Para que el sistema de tu compañero se conecte, agrega tu IP en el .env
# Ejemplo: ALLOWED_HOSTS=127.0.0.1,localhost,192.168.1.20
ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', '127.0.0.1,localhost').split(',')


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'fidelizacion',
    'rest_framework',
    'rest_framework_simplejwt.token_blacklist',
    'corsheaders',
    'api',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'sistema_tarjeta.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR.parent / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'sistema_tarjeta.wsgi.application'



DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': os.getenv('DB_NAME'),
        'USER': os.getenv('DB_USER'),
        'PASSWORD': os.getenv('DB_PASSWORD'),
        'HOST': os.getenv('DB_HOST', '127.0.0.1'),
        'PORT': os.getenv('DB_PORT', '3306'),
        'OPTIONS': {
            'charset': 'utf8mb4',
        },
    }
}


# Password validation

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


# Internationalization

LANGUAGE_CODE = 'es'

TIME_ZONE = 'America/Santiago'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)

STATIC_URL = 'static/'


# Email

MAILERS = {
    'default': {
        'BACKEND': 'django.core.mail.backends.console.EmailBackend',
    },
}


# Autenticación
# A dónde manda @login_required a quien no ha iniciado sesión,
# y a dónde ir después de iniciar sesión.
LOGIN_URL = 'fidelizacion:login'
LOGIN_REDIRECT_URL = 'fidelizacion:panel'


# =============================================================================
# API REST (Django REST Framework)
# =============================================================================
REST_FRAMEWORK = {
    # Cómo se identifica quien llama: JWT (React y otros sistemas)
    # o la sesión de Django (para probar en el navegador con la API navegable)
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ],
    # Por defecto todo pide estar autenticado
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    # Listados de 20 en 20 (?page=2)
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    # Límite de intentos de login (contra fuerza bruta)
    'DEFAULT_THROTTLE_RATES': {
        'login': '5/minute',
    },
    # Los montos salen como número en el JSON (150000.0) y no como texto
    'COERCE_DECIMAL_TO_STRING': False,
    # Errores inesperados -> JSON 500 sin detalles técnicos
    'EXCEPTION_HANDLER': 'api.errores.manejar_errores',
}

# Tokens JWT
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=30),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=1),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'AUTH_HEADER_TYPES': ('Bearer',),
}

# CORS: orígenes (React) que pueden leer las respuestas de la API
CORS_ALLOWED_ORIGINS = os.getenv(
    'CORS_ALLOWED_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173'
).split(',')


# =============================================================================
# INTEGRACIÓN CON MICRO-STORE, EL SISTEMA DEL PROFESOR (Rol Cliente /api/v1/)
# Los valores reales van en el .env (ver .env.example)
# =============================================================================
INTEGRACION_API_URL = os.getenv('INTEGRACION_API_URL', '')
# Opcionales: solo si el otro sistema pide autenticación
INTEGRACION_TOKEN = os.getenv('INTEGRACION_TOKEN', '')
INTEGRACION_LOGIN_URL = os.getenv('INTEGRACION_LOGIN_URL', '')
INTEGRACION_USUARIO = os.getenv('INTEGRACION_USUARIO', '')
INTEGRACION_CLAVE = os.getenv('INTEGRACION_CLAVE', '')
# Cómo aparece la tienda en mis movimientos
INTEGRACION_NOMBRE = os.getenv('INTEGRACION_NOMBRE', 'MICRO-STORE')
INTEGRACION_CODIGO = os.getenv('INTEGRACION_CODIGO', 'MICROSTORE')
