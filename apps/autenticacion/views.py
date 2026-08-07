from config.helpers import errores_response
import re
import time
import base64
from pathlib import Path
from django.core.cache import cache
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from apps.usuarios.models import Usuario, LoginLog
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

MAX_INTENTOS = 5
BLOQUEO_SEGUNDOS = 300  # 5 minutos
NONCE_TTL = 120         # segundos que un nonce permanece bloqueado
TIMESTAMP_MAX_AGE = 60  # segundos de tolerancia para el timestamp

KEYS_DIR = Path(__file__).resolve().parent.parent.parent / 'keys'


def _cache_key(ip, email):
    return f'login_intentos:{ip}:{email}'


def _nonce_key(nonce):
    return f'login_nonce:{nonce}'


def _get_client_ip(request):
    x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded:
        return x_forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', '')


def _decrypt_password(encrypted_b64: str) -> str:
    """Descifra la contraseña cifrada con JSEncrypt (PKCS#1 v1.5)."""
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives import serialization
    with open(KEYS_DIR / 'private_key.pem', 'rb') as f:
        private_key = serialization.load_pem_private_key(f.read(), password=None)
    decrypted = private_key.decrypt(base64.b64decode(encrypted_b64), padding.PKCS1v15())
    return decrypted.decode('utf-8')


def _validate_timestamp_nonce(data: dict):
    """
    Valida anti-replay:
    - timestamp dentro de ±60 segundos del servidor
    - nonce no usado antes (TTL 120s en caché)
    Devuelve (ok: bool, mensaje: str)
    """
    ts_ms = data.get('timestamp')
    nonce = data.get('nonce')

    if ts_ms is None or nonce is None:
        return False, 'Faltan campos de seguridad (timestamp, nonce).'

    try:
        ts_sec = int(ts_ms) / 1000.0
    except (ValueError, TypeError):
        return False, 'Timestamp inválido.'

    if abs(time.time() - ts_sec) > TIMESTAMP_MAX_AGE:
        return False, 'Solicitud expirada. Sincroniza el reloj e intenta de nuevo.'

    nonce_cache_key = _nonce_key(str(nonce))
    if cache.get(nonce_cache_key):
        return False, 'Solicitud duplicada detectada.'

    cache.set(nonce_cache_key, 1, NONCE_TTL)
    return True, ''


class PublicKeyView(APIView):
    """Entrega la clave pública RSA para que el frontend cifre la contraseña."""
    permission_classes = [AllowAny]

    def get(self, request):
        try:
            public_key = (KEYS_DIR / 'public_key.pem').read_text()
            return Response({'public_key': public_key})
        except FileNotFoundError:
            return Response(
                {'error': 'Clave pública no disponible.'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )


class LoginView(APIView):
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        operation_description=(
            "Autenticar usuario. La contraseña debe enviarse cifrada con la clave pública RSA "
            "(GET /api/auth/public-key/). Incluir timestamp (ms) y nonce para protección anti-replay."
        ),
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['email', 'password', 'timestamp', 'nonce'],
            properties={
                'email':     openapi.Schema(type=openapi.TYPE_STRING, format='email'),
                'password':  openapi.Schema(type=openapi.TYPE_STRING, description='Contraseña cifrada en base64 con RSA-OAEP'),
                'timestamp': openapi.Schema(type=openapi.TYPE_INTEGER, description='Epoch en milisegundos'),
                'nonce':     openapi.Schema(type=openapi.TYPE_STRING, description='UUID único por petición'),
            },
        ),
        responses={
            200: 'Login exitoso — devuelve tokens JWT + datos del usuario',
            400: 'Campos inválidos o timestamp expirado',
            401: 'Credenciales inválidas',
            403: 'Usuario inactivo',
            429: 'Demasiados intentos fallidos',
        }
    )
    def post(self, request):
        email    = request.data.get('email', '')
        password = request.data.get('password', '')
        ip         = _get_client_ip(request)
        user_agent = request.META.get('HTTP_USER_AGENT', '')

        # Validación de presencia
        errores = {}
        if not email or not str(email).strip():
            errores['email'] = 'El email es requerido.'
        if not password:
            errores['password'] = 'La contraseña es requerida.'
        if errores:
            return Response({'errores': errores_response(errores)}, status=status.HTTP_400_BAD_REQUEST)

        email = str(email).strip().lower()

        # Validación de formato de email
        if not re.match(r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$', email):
            return Response(
                {'errores': {'email': 'Formato de email inválido.'}},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Anti-replay: timestamp + nonce
        ok, msg = _validate_timestamp_nonce(request.data)
        if not ok:
            return Response({'error': msg}, status=status.HTTP_400_BAD_REQUEST)

        # Rate limiting por IP + email
        cache_key = _cache_key(ip, email)
        intentos  = cache.get(cache_key, 0)

        if intentos >= MAX_INTENTOS:
            minutos = BLOQUEO_SEGUNDOS // 60
            return Response(
                {'error': f'Demasiados intentos fallidos. Intenta de nuevo en {minutos} minutos.'},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )

        # Descifrar contraseña RSA (acepta texto plano como fallback en desarrollo)
        try:
            password_plain = _decrypt_password(password)
        except Exception:
            password_plain = password

        # Verificar credenciales
        try:
            user = Usuario.objects.get(email=email)
        except Usuario.DoesNotExist:
            cache.set(cache_key, intentos + 1, BLOQUEO_SEGUNDOS)
            LoginLog.objects.create(email=email, exitoso=False, ip=ip, user_agent=user_agent)
            return Response({'error': 'Credenciales inválidas.'}, status=status.HTTP_401_UNAUTHORIZED)

        if not user.check_password(password_plain):
            cache.set(cache_key, intentos + 1, BLOQUEO_SEGUNDOS)
            LoginLog.objects.create(email=email, exitoso=False, ip=ip, user_agent=user_agent)
            return Response({'error': 'Credenciales inválidas.'}, status=status.HTTP_401_UNAUTHORIZED)

        if not user.is_active:
            LoginLog.objects.create(email=email, exitoso=False, ip=ip, user_agent=user_agent, rol=user.rol)
            return Response(
                {'error': 'Cuenta deshabilitada. Contacte al administrador.'},
                status=status.HTTP_403_FORBIDDEN
            )

        if not user.estado:
            LoginLog.objects.create(email=email, exitoso=False, ip=ip, user_agent=user_agent, rol=user.rol)
            return Response(
                {'error': 'Usuario inactivo. Contacte al coordinador.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Login exitoso
        cache.delete(cache_key)
        LoginLog.objects.create(email=email, exitoso=True, ip=ip, user_agent=user_agent, rol=user.rol)
        refresh = RefreshToken.for_user(user)
        return Response({
            'id':       user.id,
            'nombre':   user.nombre,
            'apellido': user.apellido,
            'email':    user.email,
            'rol':      user.rol,
            'access':   str(refresh.access_token),
            'refresh':  str(refresh),
        }, status=status.HTTP_200_OK)


class LogoutView(APIView):
    """Invalida el refresh token del usuario."""

    @swagger_auto_schema(
        operation_description="Cerrar sesión invalidando el refresh token.",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['refresh'],
            properties={
                'refresh': openapi.Schema(type=openapi.TYPE_STRING, description='Refresh token a invalidar'),
            },
        ),
        responses={200: 'Sesión cerrada', 400: 'Token inválido o no proporcionado'}
    )
    def post(self, request):
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return Response(
                {'error': 'El refresh token es requerido.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except Exception:
            return Response(
                {'error': 'Token inválido o ya expirado.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        return Response({'mensaje': 'Sesión cerrada correctamente.'}, status=status.HTTP_200_OK)