"""
Mixins de control de acceso por rol, reutilizables desde cualquier
vista basada en clases del proyecto.
"""
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin

from core.choices import Rol


class RolRequeridoMixin(LoginRequiredMixin, UserPassesTestMixin):
    """
    Uso:
        class MiVista(RolRequeridoMixin, ListView):
            roles_permitidos = [Rol.COORDINADOR]

    El Administrador siempre pasa, sin importar `roles_permitidos`,
    porque tiene acceso total según el diseño de roles del sistema.
    """
    roles_permitidos: list[str] = []
    raise_exception = False

    def test_func(self):
        user = self.request.user
        if not user.is_authenticated:
            return False
        if user.rol == Rol.ADMINISTRADOR:
            return True
        return user.rol in self.roles_permitidos

    def handle_no_permission(self):
        from django.contrib import messages
        from django.shortcuts import redirect

        if self.request.user.is_authenticated:
            messages.error(self.request, "No tienes permiso para acceder a esa sección.")
            return redirect("usuarios:post_login")
        return super().handle_no_permission()
