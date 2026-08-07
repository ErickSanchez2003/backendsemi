from rest_framework import serializers
from .models import Proyecto
from apps.usuarios.models import Usuario
from apps.usuarios.serializers import UsuarioResumenSerializer
from apps.modalidades.serializers import ModalidadSerializer


class ProyectoSerializer(serializers.ModelSerializer):
    # Campos de solo lectura (detalle)
    asesor_detalle = UsuarioResumenSerializer(source='asesor', read_only=True)
    jurado_detalle = UsuarioResumenSerializer(source='jurado', read_only=True)
    modalidad_detalle = ModalidadSerializer(source='modalidad', read_only=True)

    # estudiantes: acepta lista de IDs en escritura, devuelve objetos en lectura
    estudiantes = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Usuario.objects.filter(rol='estudiante'),
        error_messages={'does_not_exist': 'El estudiante con id {pk_value} no existe.'},
    )

    class Meta:
        model = Proyecto
        fields = [
            'id', 'titulo', 'descripcion',
            'modalidad', 'modalidad_detalle',
            'estudiantes',
            'asesor', 'asesor_detalle',
            'jurado', 'jurado_detalle',
            'estado', 'fecha_creacion', 'fecha_actualizacion',
        ]
        read_only_fields = ['id', 'fecha_creacion', 'fecha_actualizacion']
        extra_kwargs = {
            'titulo': {
                'error_messages': {
                    'blank': 'El título no puede estar vacío.',
                    'required': 'El título es requerido.',
                    'max_length': 'El título no puede superar los 255 caracteres.',
                }
            },
            'modalidad': {
                'error_messages': {
                    'required': 'La modalidad es requerida.',
                    'does_not_exist': 'La modalidad seleccionada no existe.',
                    'null': 'La modalidad no puede ser nula.',
                }
            },
            'asesor': {
                'error_messages': {
                    'does_not_exist': 'El asesor con id {pk_value} no existe.',
                }
            },
            'jurado': {
                'error_messages': {
                    'does_not_exist': 'El jurado con id {pk_value} no existe.',
                }
            },
            'estado': {
                'error_messages': {
                    'invalid_choice': '"{input}" no es un estado válido. Opciones: propuesta, en_revision, aprobado, en_desarrollo, sustentacion, finalizado, rechazado.',
                }
            },
        }

    def to_representation(self, instance):
        """En la respuesta, reemplaza los IDs de estudiantes por objetos detallados."""
        rep = super().to_representation(instance)
        rep['estudiantes'] = UsuarioResumenSerializer(
            instance.estudiantes.all(), many=True
        ).data
        return rep

    def validate_titulo(self, value):
        value = value.strip()
        if len(value) < 5:
            raise serializers.ValidationError('El título debe tener al menos 5 caracteres.')
        return value

    def validate_estudiantes(self, value):
        if not value:
            raise serializers.ValidationError('El proyecto debe tener al menos un estudiante.')
        if len(value) > 5:
            raise serializers.ValidationError('Un proyecto no puede tener más de 5 estudiantes.')
        return value

    def validate_asesor(self, value):
        if value and value.rol != 'asesor':
            raise serializers.ValidationError('El usuario asignado como asesor debe tener rol "asesor".')
        return value

    def validate_jurado(self, value):
        if value and value.rol != 'jurado':
            raise serializers.ValidationError('El usuario asignado como jurado debe tener rol "jurado".')
        return value

    def validate(self, data):
        asesor = data.get('asesor')
        jurado = data.get('jurado')
        if asesor and jurado and asesor == jurado:
            raise serializers.ValidationError(
                {'jurado': 'El jurado no puede ser la misma persona que el asesor.'}
            )
        return data