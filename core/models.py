from django.conf import settings
from django.db import models


class SoftDeleteQuerySet(models.QuerySet):
    def activos(self):
        return self.filter(eliminado=False)


class SoftDeleteManager(models.Manager):
    """
    Manager por defecto: solo trae registros no eliminados.
    Usar `todos_objects` (definido en cada modelo) para acceder
    también a los eliminados cuando se necesite (p.ej. auditoría).
    """
    def get_queryset(self):
        return SoftDeleteQuerySet(self.model, using=self._db).filter(eliminado=False)


class BaseModel(models.Model):
    """
    Modelo base para toda la aplicación.

    Reglas del sistema aplicadas aquí:
    - Nunca se eliminan registros físicamente (soft delete).
    - Todo objeto queda trazado: quién y cuándo lo creó/modificó.
    """
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="%(app_label)s_%(class)s_creados",
    )
    eliminado = models.BooleanField(default=False)
    eliminado_en = models.DateTimeField(null=True, blank=True)

    objects = SoftDeleteManager()
    todos_objects = models.Manager()

    class Meta:
        abstract = True

    def soft_delete(self):
        from django.utils import timezone

        self.eliminado = True
        self.eliminado_en = timezone.now()
        self.save(update_fields=["eliminado", "eliminado_en"])
