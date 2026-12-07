from django.urls import path, register_converter

from . import views
from .registry import MODULES


class ModuleConverter:
    regex = "|".join(MODULES.keys())

    def to_python(self, value):
        return value

    def to_url(self, value):
        return value


register_converter(ModuleConverter, "module")

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("search/", views.search, name="search"),
    path("calendar/", views.calendar_view, name="calendar"),
    path("profile/", views.profile, name="profile"),
    path("leads/<str:pk>/convert/", views.lead_convert, name="lead_convert"),
    path("documents/<str:pk>/download/", views.document_download, name="document_download"),
    path("<module:module>/", views.module_list, name="list"),
    path("<module:module>/new/", views.record_form, name="create"),
    path("<module:module>/export/", views.export_csv, name="export"),
    path("<module:module>/import/", views.import_view, name="import"),
    path("<module:module>/board/", views.kanban, name="kanban"),
    path("<module:module>/<str:pk>/", views.detail, name="detail"),
    path("<module:module>/<str:pk>/edit/", views.record_form, name="edit"),
    path("<module:module>/<str:pk>/delete/", views.delete_view, name="delete"),
    path("<module:module>/<str:pk>/move/", views.kanban_move, name="move"),
]
