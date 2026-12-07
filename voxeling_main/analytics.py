import hashlib
import logging
import re
import secrets
from datetime import timedelta
from urllib.parse import urlparse

from django.db import DatabaseError, IntegrityError, transaction
from django.db.models import Count
from django.conf import settings
from django.utils import timezone, translation

from .models import VisitSalt, PageView, ContactSubmission, DailyStat, Page

logger = logging.getLogger(__name__)

# Mesure d'audience sans cookie : une visite = un visiteur sur une journée.
# L'IP n'est jamais enregistrée ; son empreinte change chaque jour avec le sel.

RAW_DATA_DAYS = 395  # 13 mois

IGNORED_PREFIXES = ("/gestionara/", "/api/", "/admin/", "/static/", "/media/")

BOT_PATTERN = re.compile(
    r"bot|crawl|spider|slurp|archiver|fetch|monitor|scan|preview|headless|lighthouse"
    r"|curl|wget|python|httpx|java/|go-http|okhttp|facebookexternalhit",
    re.IGNORECASE
)

SEARCH_ENGINES = ("google.", "bing.", "duckduckgo.", "qwant.", "ecosia.", "yahoo.", "yandex.", "baidu.", "search.brave.", "startpage.", "lilo.")

SOCIAL_NETWORKS = (
    "facebook.", "instagram.", "linkedin.", "lnkd.in", "twitter.", "t.co", "x.com",
    "pinterest.", "youtube.", "tiktok.", "reddit.", "threads.", "bsky.", "mastodon."
)

STATIC_PAGE_TITLES = {
    "/": "Accueil",
    "/contact/": "Contact",
    "/success/": "Message envoyé",
    "/legal/": "Mentions légales",
    "/privacy/": "Confidentialité",
    "/plan/": "Plan du site",
}

def is_bot(user_agent):
    return not user_agent or bool(BOT_PATTERN.search(user_agent))

def should_count(request, response):
    if request.method != "GET" or response.status_code != 200:
        return False
    if not response.get("Content-Type", "").startswith("text/html"):
        return False
    if request.path.startswith(IGNORED_PREFIXES):
        return False
    # L'équipe qui consulte son propre site ne fausse pas les chiffres
    if getattr(request, "user", None) is not None and request.user.is_authenticated:
        return False
    # Pages préchargées par le navigateur : pas encore vues
    if "prefetch" in request.headers.get("Sec-Purpose", "") or request.headers.get("Purpose") == "prefetch":
        return False
    return not is_bot(request.headers.get("User-Agent", ""))

def client_ip(request):
    # nginx transmet l'IP d'origine dans X-Real-IP (voir le README)
    return request.headers.get("X-Real-IP") or request.META.get("REMOTE_ADDR", "")

def daily_salt(day):
    salt = VisitSalt.objects.filter(day=day).first()
    if salt:
        return salt.value

    try:
        with transaction.atomic():
            salt = VisitSalt.objects.create(day=day, value=secrets.token_hex(32))
    except IntegrityError:
        # Un autre processus vient de créer le sel du jour
        return VisitSalt.objects.get(day=day).value

    # Sans les anciens sels, les empreintes passées ne peuvent plus être recalculées
    VisitSalt.objects.filter(day__lt=day).delete()
    return salt.value

def visitor_hash(request, day):
    raw = f"{daily_salt(day)}|{client_ip(request)}|{request.headers.get('User-Agent', '')}"
    return hashlib.sha256(raw.encode()).hexdigest()

def traffic_source(request):
    referrer_host = (urlparse(request.headers.get("Referer", "")).hostname or "").lower()
    if not referrer_host:
        return PageView.Source.DIRECT, ""
    if referrer_host == request.get_host().split(":")[0].lower():
        return PageView.Source.INTERNAL, ""

    host = referrer_host.removeprefix("www.").removeprefix("m.")
    if host.startswith(SEARCH_ENGINES):
        return PageView.Source.SEARCH, host
    if host.startswith(SOCIAL_NETWORKS):
        return PageView.Source.SOCIAL, host
    return PageView.Source.WEBSITE, host

def device_type(user_agent):
    user_agent = user_agent.lower()
    if "ipad" in user_agent or "tablet" in user_agent or ("android" in user_agent and "mobile" not in user_agent):
        return PageView.Device.TABLET
    if "mobi" in user_agent or "iphone" in user_agent or "android" in user_agent:
        return PageView.Device.MOBILE
    return PageView.Device.DESKTOP

def record_page_view(request):
    day = timezone.localdate()
    source, referrer_host = traffic_source(request)
    PageView.objects.create(
        day=day,
        path=request.path[:255],
        visitor=visitor_hash(request, day),
        source=source,
        referrer_host=referrer_host[:255],
        device=device_type(request.headers.get("User-Agent", ""))
    )

def record_contact():
    ContactSubmission.objects.create(day=timezone.localdate())

class PageViewMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if should_count(request, response):
            # Une mesure ratée ne doit jamais casser une page du site
            try:
                record_page_view(request)
            except DatabaseError:
                logger.exception("Enregistrement de la visite impossible")
        return response

# Lecture des statistiques pour le tableau de bord

def period_totals(start, end):
    views = PageView.objects.filter(day__range=(start, end))
    contacts = ContactSubmission.objects.filter(day__range=(start, end)).count()
    # Le sel change chaque jour : un visiteur distinct par jour = une visite
    daily = views.values("day").annotate(views=Count("id"), visits=Count("visitor", distinct=True))
    totals = {
        "views": sum(row["views"] for row in daily),
        "visits": sum(row["visits"] for row in daily),
        "contacts": contacts,
    }

    # Jours plus anciens que 13 mois : seuls les agrégats existent encore
    archived = DailyStat.objects.filter(day__range=(start, end))
    for stat in archived:
        totals["views"] += stat.views
        totals["visits"] += stat.visits
        totals["contacts"] += stat.contacts
    return totals

def visits_by(queryset, field):
    # Une visite = un visiteur sur une journée : on compte jour par jour, puis on additionne
    totals = {}
    for row in queryset.values(field, "day").annotate(visits=Count("visitor", distinct=True)):
        totals[row[field]] = totals.get(row[field], 0) + row["visits"]
    return totals

def page_title(path, titles):
    # /en/contact/ : la page fixe "Contact", dans sa version anglaise
    language = translation.get_language_from_path(path)
    static_path = path[len(language) + 1:] if language else path
    if static_path in STATIC_PAGE_TITLES:
        title = STATIC_PAGE_TITLES[static_path]
        return f"{title} ({language})" if language else title
    return titles.get(path.strip("/"), path)

def page_titles():
    return {
        page.get_absolute_url().strip("/"): page.title if page.language == settings.LANGUAGE_CODE else f"{page.title} ({page.language})"
        for page in Page.objects.only("slug", "language", "title")
    }

def dashboard_stats(days):
    end = timezone.localdate()
    start = end - timedelta(days=days - 1)
    previous_end = start - timedelta(days=1)
    previous_start = previous_end - timedelta(days=days - 1)

    views = PageView.objects.filter(day__range=(start, end))

    by_day = {
        row["day"]: row
        for row in views.values("day").annotate(views=Count("id"), visits=Count("visitor", distinct=True))
    }
    contacts_by_day = {
        row["day"]: row["count"]
        for row in ContactSubmission.objects.filter(day__range=(start, end)).values("day").annotate(count=Count("id"))
    }
    series = []
    for offset in range(days):
        day = start + timedelta(days=offset)
        row = by_day.get(day, {})
        series.append({
            "day": day.isoformat(),
            "views": row.get("views", 0),
            "visits": row.get("visits", 0),
            "contacts": contacts_by_day.get(day, 0),
        })

    titles = page_titles()
    top_pages = [
        {"path": row["path"], "title": page_title(row["path"], titles), "views": row["views"]}
        for row in views.values("path").annotate(views=Count("id")).order_by("-views", "path")[:10]
    ]

    # Une visite compte une fois par source d'arrivée : la navigation interne n'en est pas une
    sources = visits_by(views.exclude(source=PageView.Source.INTERNAL), "source")
    devices = visits_by(views, "device")
    referrers = sorted(
        visits_by(views.exclude(referrer_host=""), "referrer_host").items(),
        key=lambda item: (-item[1], item[0])
    )[:5]

    return {
        "days": days,
        "start": start.isoformat(),
        "end": end.isoformat(),
        "series": series,
        "totals": period_totals(start, end),
        "previous": period_totals(previous_start, previous_end),
        "top_pages": top_pages,
        "sources": [
            {"key": key, "label": label, "visits": sources.get(key, 0)}
            for key, label in PageView.Source.choices if key != PageView.Source.INTERNAL
        ],
        "devices": [
            {"key": key, "label": label, "visits": devices.get(key, 0)}
            for key, label in PageView.Device.choices
        ],
        "referrers": [{"host": host, "visits": visits} for host, visits in referrers],
    }

# Conservation : données brutes 13 mois au plus, agrégats ensuite

@transaction.atomic
def archive_old_stats(today=None):
    today = today or timezone.localdate()
    limit = today - timedelta(days=RAW_DATA_DAYS)

    old_views = PageView.objects.filter(day__lt=limit)
    old_contacts = ContactSubmission.objects.filter(day__lt=limit)

    daily = {
        row["day"]: row
        for row in old_views.values("day").annotate(views=Count("id"), visits=Count("visitor", distinct=True))
    }
    contacts = {
        row["day"]: row["count"]
        for row in old_contacts.values("day").annotate(count=Count("id"))
    }

    for day in set(daily) | set(contacts):
        stat, _ = DailyStat.objects.get_or_create(day=day)
        stat.views += daily.get(day, {}).get("views", 0)
        stat.visits += daily.get(day, {}).get("visits", 0)
        stat.contacts += contacts.get(day, 0)
        stat.save()

    deleted_views, _ = old_views.delete()
    deleted_contacts, _ = old_contacts.delete()
    return deleted_views + deleted_contacts
