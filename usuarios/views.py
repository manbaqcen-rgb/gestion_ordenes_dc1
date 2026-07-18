from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.urls import reverse

from core.choices import Rol
from .forms import LoginForm


class LoginView(auth_views.LoginView):
    template_name = "registration/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True


@login_required
def post_login_redirect(request):
    """
    Cada rol aterriza en la pantalla que le corresponde nada más
    iniciar sesión, en vez de mostrar un dashboard genérico.
    """
    user = request.user
    if user.rol == Rol.CONTRATISTA:
        return redirect(reverse("cotizaciones:mis_cotizaciones"))
    if user.rol == Rol.COORDINADOR:
        return redirect(reverse("ordenes:bandeja_coordinador"))
    if user.rol == Rol.JEFE:
        return redirect(reverse("ordenes:bandeja_jefe"))
    # Administrador u otro caso: vista general de órdenes emitidas
    return redirect(reverse("ordenes:lista_ordenes"))
