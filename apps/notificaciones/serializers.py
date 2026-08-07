from rest_framework import serializers
from .models import Notificacion
from apps.usuarios.models import Usuario


class NotificacionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notificacion
        fields = ['id', 'usuario', 'mensaje', 'leida', 'fecha_creacion']
        read_only_fields = ['id', 'fecha_creacion']
        extra_kwargs = {
            'usuario': {
                'error_messages': {
                    'required': 'El usuario destinatario es requerido.',
                    'does_not_exist': 'El usuario con id {pk_value} no existe.',
                    'null': 'El usuario no puede ser nulo.',
                }
            },
            'mensaje': {
                'error_messages': {
                    'blank': 'El mensaje no puede estar vacío.',
                    'required': 'El mensaje es requerido.',
                }
            },
        }

    def validate_mensaje(self, value):
        value = value.strip()
        if len(value) < 5:
            raise serializers.ValidationError('El mensaje debe tener al menos 5 caracteres.')
        if len(value) > 1000:
            raise serializers.ValidationError('El mensaje no puede superar los 1000 caracteres.')
        return value

    def validate_leida(self, value):
        # En creación siempre debe ser False; no se puede crear una notificación ya leída
        if self.instance is None and value is True:
            raise serializers.ValidationError('Una nueva notificación no puede marcarse como leída al crearla.')
        return value