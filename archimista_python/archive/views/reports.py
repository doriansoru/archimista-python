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

from archimista_python.archive import report_content, report_lists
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
    return html_pdf(doc.title, to_html(doc), base_url)


def html_pdf(title, content, base_url):
    from weasyprint import HTML
    html = render_to_string('archive/report_print.html', {'title': title, 'content': content})
    return HTML(string=html, base_url=base_url, url_fetcher=_pdf_url_fetcher(base_url)).write_pdf()


def download(name, content, extension, content_type):
    response = HttpResponse(content, content_type=content_type)
    response['Content-Disposition'] = f'attachment; filename="{name}-{int(time.time())}.{extension}"'
    return response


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
        return download(self.name, content, extension, content_type)


class InventoryReportView(ReportView):
    name, model, build = 'inventory', Fond, report_content.inventory
    caption = 'Inventario di complesso archivistico'


class ProjectReportView(ReportView):
    name, model, build = 'project', Project, report_content.project_report
    caption = 'Report per progetto'


class CustodianReportView(ReportView):
    name, model, build = 'custodian', Custodian, report_content.custodian_report
    caption = 'Report per soggetto conservatore'


class FondListView(View):
    """Elenco di un complesso, in anteprima e in PDF (?format=pdf)."""
    name = caption = build = None

    def get(self, request, pk):
        return self.respond(request, get_object_or_404(Fond, pk=pk), {})

    def content(self, fond, preview):
        return type(self).build(fond)

    def respond(self, request, fond, context):
        pdf = request.GET.get('format') == 'pdf'
        context = {'caption': self.caption, 'fond': fond, **self.content(fond, not pdf), **context}
        if pdf:
            content = render_to_string('archive/_report_list.html', context)
            title = f'{self.caption} — {fond.name}'
            return download(self.name, html_pdf(title, content, request.build_absolute_uri('/')), 'pdf',
                            'application/pdf')
        return render(request, 'archive/report_list.html', context)


class SummaryReportView(FondListView):
    name, caption, build = 'summary', 'Struttura complesso archivistico', report_lists.summary


class CreatorsReportView(FondListView):
    name, caption, build = 'creators', 'Lista soggetti produttori', report_lists.creators


class UnitsReportView(FondListView):
    """Unità: anche CSV e XLSX, con la scelta del livello (?level=, ?subtree=0) e dell'ordine (?order=)."""
    name, caption = 'units', 'Lista unità'

    def get(self, request, pk):
        level = request.GET.get('level', '')
        fond = get_object_or_404(Fond, pk=int(level) if level.isdecimal() and len(level) < 19 else pk)
        self.list = units = report_lists.UnitList(fond, request.GET.get('subtree') != '0', request.GET.get('order'))
        kind = request.GET.get('format')
        if kind == 'csv':
            return download(self.name, report_lists.to_csv(units.records()), 'csv', 'text/csv; charset=utf-8')
        if kind == 'xlsx':
            return download(self.name, report_lists.to_xlsx(units.records()), 'xlsx',
                            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        params = request.GET.copy()
        params.pop('format', None)
        return self.respond(request, units.fond, {
            'list': units, 'orders': report_lists.ORDERS, 'preview': report_lists.PREVIEW, 'query': params.urlencode(),
            'empty': 'Non sono presenti unità nei livelli selezionati.'})

    def content(self, fond, preview):
        return self.list.table(preview)


class LabelsReportView(UnitsReportView):
    name, caption = 'labels', 'Etichette unità'

    def content(self, fond, preview):
        return self.list.labels(preview)
