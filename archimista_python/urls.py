"""
URL configuration for archimista_python project.
"""
from django.contrib import admin
from django.contrib.staticfiles.views import serve as serve_static
from django.urls import path, include, re_path
from django_select2 import urls as select2_urls

from archimista_python.archive.views.media import protected_media

urlpatterns = [
    path('admin/', admin.site.urls),
    path('select2/', include(select2_urls)),
    # L'app gira in locale senza un web server davanti: i file statici li serve
    # Django anche con DEBUG=False ("insecure" indica solo che è meno efficiente
    # di un web server dedicato; i file sono comunque pubblici).
    re_path(r'^static/(?P<path>.*)$', serve_static, {'insecure': True}, name='static'),
    path('media/<path:path>', protected_media, name='media'),
    path('', include('archimista_python.archive.urls')),
]
