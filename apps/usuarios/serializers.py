import re
from rest_framework import serializers
from .models import Usuario


class UsuarioSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        min_length=8,
        error_messages={
            'min_length': 'La contraseña debe tener al menos 8 caracteres.',
            'blank': 'La contraseña no puede estar vacía.',
            'required': 'La contraseña es requerida.',
        }
    )

    class Meta:
        model = Usuario
        fields = [
            'id', 'identificacion', 'nombre', 'apellido',
            'email', 'password', 'rol', 'estado', 'fecha_creacion',
        ]
        read_only_fields = ['id', 'fecha_creacion']
        extra_kwargs = {
            'identificacion': {
                'error_messages': {
                    'unique': 'Ya existe un usuario con esa identificación.',
                    'max_length': 'La identificación no puede superar los 20 caracteres.',
                }
            },
            'nombre': {
                'error_messages': {
                    'blank': 'El nombre no puede estar vacío.',
                    'required': 'El nombre es requerido.',
                    'max_length': 'El nombre no puede superar los 100 caracteres.',
                }
            },
            'apellido': {
                'error_messages': {
                    'blank': 'El apellido no puede estar vacío.',
                    'required': 'El apellido es requerido.',
                    'max_length': 'El apellido no puede superar los 100 caracteres.',
                }
            },
            'email': {
                'error_messages': {
                    'blank': 'El email no puede estar vacío.',
                    'required': 'El email es requerido.',
                    'invalid': 'Ingresa un correo electrónico válido.',
                    'unique': 'Ya existe un usuario registrado con ese email.',
                }
            },
            'rol': {
                'error_messages': {
                    'invalid_choice': '"{input}" no es un rol válido. Opciones: estudiante, asesor, coordinador, jurado.',
                }
            },
        }

    def validate_identificacion(self, value):
        if value:
            value = value.strip()
            if not re.match(r'^\d{5,20}$', value):
                raise serializers.ValidationError(
                    'La identificación debe contener solo números y tener entre 5 y 20 dígitos.'
                )
        return value

    def validate_nombre(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError('El nombre debe tener al menos 2 caracteres.')
        if not re.match(r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ\s]+$', value):
            raise serializers.ValidationError('El nombre solo puede contener letras y espacios.')
        return value

    def validate_apellido(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError('El apellido debe tener al menos 2 caracteres.')
        if not re.match(r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ\s]+$', value):
            raise serializers.ValidationError('El apellido solo puede contener letras y espacios.')
        return value

    def validate_password(self, value):
        if not re.search(r'[A-Za-z]', value):
            raise serializers.ValidationError('La contraseña debe contener al menos una letra.')
        if not re.search(r'\d', value):
            raise serializers.ValidationError('La contraseña debe contener al menos un número.')
        return value

    def validate_email(self, value):
        return value.strip().lower()

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = Usuario(**validated_data)
        user.set_password(password)
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class UsuarioResumenSerializer(serializers.ModelSerializer):
    class Meta:
        model = Usuario
        fields = ['id', 'identificacion', 'nombre', 'apellido', 'email', 'rol']