def errores_response(errores: dict) -> dict:
    """
    Convierte {campo: 'mensaje'} -> {campo: ['mensaje']}
    para que el frontend Angular pueda hacer v.join(', ') correctamente.
    """
    return {k: [v] if isinstance(v, str) else v for k, v in errores.items()}