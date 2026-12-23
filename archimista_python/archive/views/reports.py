"""Report in anteprima, PDF e RTF: inventario, progetto, conservatore.

Il contenuto è in report_content.py, i formati in report_render.py: qui solo richieste e risposte.
"""

import mimetypes
import time
from urllib.parse import unquote, urlsplit

from django.conf import settings
from django.contrib.staticfiles import finders
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.views import View

from archimista_python.archive import report_content
from archimista_python.archive.models import Custodian, Fond, Project, UserProfile
from archimista_python.archive.report_render import to_html, to_rtf


def _pdf_url_fetcher(base_url):
    """Risorse per WeasyPrint: solo file statici letti dal disco e URL data:.

    Niente richieste di rete: il server non deve richiamare se stesso e il testo
    di una scheda non deve poter far leggere siti esterni o file locali.
    """
    from weasyprint.urls import URLFetcher, URLFetcherResponse

    origin = urlsplit(base_url)[:2]

    class LocalFetcher(URLFetcher):
        def fetch(self, url, headers=None):
            parts = urlsplit(url)
            if parts.scheme == 'data':
                return super().fetch(url, headers)
            if parts[:2] == origin and parts.path.startswith(settings.STATIC_URL):
                path = finders.find(unquote(parts.path[len(settings.STATIC_URL):]))
                if path:
                    content_type = mimetypes.guess_type(path)[0] or 'application/octet-stream'
                    return URLFetcherResponse(url, open(path, 'rb'), {'Content-Type': content_type})
            raise ValueError(f'Risorsa non consentita nel PDF: {url}')

    return LocalFetcher(allowed_protocols=['data'])


def report_pdf(doc, base_url='http://localhost/'):
    from weasyprint import HTML
    html = render_to_string('archive/report_print.html', {'title': doc.title, 'content': to_html(doc)})
    return HTML(string=html, base_url=base_url, url_fetcher=_pdf_url_fetcher(base_url)).write_pdf()


class ReportIndexView(View):
    """Pagina iniziale dei report."""

    def get(self, request):
        return render(request, 'archive/report_index.html', report_content.index_lists())


class ReportView(View):
    """Anteprima, PDF (?format=pdf) e RTF (?format=rtf); con POST si scelgono i campi."""
    name = model = build = caption = None

    def get(self, request, pk):
        obj = get_object_or_404(self.model, pk=pk)
        profile = UserProfile.objects.filter(user=request.user).first()
        chosen = report_content.Settings(profile.report_settings.get(self.name) if profile else None)
        doc = type(self).build(obj, chosen)
        kind = request.GET.get('format')
        if kind == 'pdf':
            return self.download(report_pdf(doc, request.build_absolute_uri('/')), 'pdf', 'application/pdf')
        if kind == 'rtf':
            return self.download(to_rtf(doc), 'rtf', 'application/rtf')
        return render(request, 'archive/report.html', {
            'caption': self.caption, 'doc': doc, 'content': to_html(doc), 'tabs': chosen.tabs()})

    def post(self, request, pk):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        profile.report_settings[self.name] = report_content.Settings.from_post(request.POST)
        profile.save(update_fields=['report_settings'])
        return redirect(request.path)

    def download(self, content, extension, content_type):
        response = HttpResponse(content, content_type=content_type)
        response['Content-Disposition'] = f'attachment; filename="{self.name}-{int(time.time())}.{extension}"'
        return response


class InventoryReportView(ReportView):
    name, model, build = 'inventory', Fond, report_content.inventory
    caption = 'Inventario di complesso archivistico'


class ProjectReportView(ReportView):
    name, model, build = 'project', Project, report_content.project_report
    caption = 'Report per progetto'


class CustodianReportView(ReportView):
    name, model, build = 'custodian', Custodian, report_content.custodian_report
    caption = 'Report per soggetto conservatore'
