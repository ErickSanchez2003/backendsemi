from rest_framework import serializers
from .models import Modalidad


class ModalidadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Modalidad
        fields = ['id', 'nombre', 'duracion_meses', 'descripcion']
        extra_kwargs = {
            'nombre': {
                'error_messages': {
                    'blank': 'El nombre de la modalidad no puede estar vacío.',
                    'required': 'El nombre es requerido.',
                    'max_length': 'El nombre no puede superar los 100 caracteres.',
                    'unique': 'Ya existe una modalidad con ese nombre.',
                }
            },
            'duracion_meses': {
                'error_messages': {
                    'required': 'La duración en meses es requerida.',
                    'invalid': 'Ingresa un número entero válido para la duración.',
                    'null': 'La duración no puede ser nula.',
                }
            },
        }

    def validate_nombre(self, value):
        value = value.strip()
        if len(value) < 3:
            raise serializers.ValidationError('El nombre debe tener al menos 3 caracteres.')
        return value

    def validate_duracion_meses(self, value):
        if value <= 0:
            raise serializers.ValidationError('La duración debe ser mayor a 0 meses.')
        if value > 60:
            raise serializers.ValidationError('La duración no puede superar los 60 meses.')
        return value