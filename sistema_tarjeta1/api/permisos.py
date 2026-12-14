from rest_framework.permissions import BasePermission


def es_sistema_externo(usuario):
    """True si la cuenta pertenece a otro sistema (un compañero)."""
    return hasattr(usuario, "sistema_externo")


class EsOperador(BasePermission):
    message = "No tienes permiso para realizar esta acción."

    def has_permission(self, request, view):
        usuario = request.user

        # Debe haber iniciado sesión (token válido)
        if not usuario or not usuario.is_authenticated:
            return False

        # Las cuentas de otros sistemas solo pueden usar /api/v1/
        if es_sistema_externo(usuario):
            self.message = "Las cuentas de integración solo pueden usar /api/v1/."
            return False

        # Eliminar es solo para administradores (is_staff)
        if request.method == "DELETE" and not usuario.is_staff:
            self.message = "Solo un administrador puede eliminar registros."
            return False

        return True


class EsSistemaExterno(BasePermission):
    message = "Esta cuenta no está registrada como sistema externo."

    def has_permission(self, request, view):
        usuario = request.user
        return bool(usuario and usuario.is_authenticated and es_sistema_externo(usuario))
