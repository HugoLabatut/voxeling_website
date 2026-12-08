from pathlib import Path

from django.core.files import File
from django.db import migrations

# Site Voxeling existant (avant la 0.9, son identité était écrite dans les gabarits) :
# l'identité, le logo et l'icône sont repris. Une nouvelle installation reste vierge.
VOXELING_IDENTITY = {
    "company_name": "Hugo LABATUT, Entreprise Voxeling",
    "legal_form": "Entrepreneur individuel (EI)",
    "address": "21 chemin des peupliers, 24290 Montignac-Lascaux",
    "email": "contact@entreprise-voxeling.com",
    "siren": "132395757",
    "naf_code": "62.01Z",
    "vat_exempt": True,
    "publisher": "Hugo LABATUT",
    "host_name": "OVH SAS",
    "host_address": "2 rue Kellermann, 59100 Roubaix",
    "host_phone": "1007 (depuis la France) ; +33 9 72 10 10 07 (depuis l'étranger)",
    "host_url": "https://www.ovhcloud.com/",
    "description": "Créateur d'environnement numérique",
}

IMAGES = Path(__file__).resolve().parent.parent / "static" / "voxeling_main" / "images"

def import_image(Media, filename, alt):
    path = IMAGES / filename
    if not path.exists():
        return None
    with path.open("rb") as source:
        media = Media(alt=alt, original_name=filename, size=path.stat().st_size)
        media.file.save(filename, File(source), save=False)
    media.save()
    return media

def keep_voxeling_identity(apps, schema_editor):
    SiteStyle = apps.get_model("voxeling_main", "SiteStyle")
    SiteIdentity = apps.get_model("voxeling_main", "SiteIdentity")
    Media = apps.get_model("voxeling_main", "Media")

    style = SiteStyle.objects.filter(pk=1, site_name="Voxeling").first()
    if style is None or SiteIdentity.objects.exists():
        return
    SiteIdentity.objects.create(pk=1, **VOXELING_IDENTITY)
    if style.logo_id is None:
        style.logo = import_image(Media, "etr_vxl_logo_blue.svg", "Logo Voxeling")
    if style.favicon_id is None:
        style.favicon = import_image(Media, "favicon.png", "Icône Voxeling")
    style.save()


class Migration(migrations.Migration):
    # À part de 0009 : PostgreSQL crée les index de 0009 à la fin de la migration,
    # et refuse de les créer après une modification de données dans la même transaction

    dependencies = [
        ('voxeling_main', '0009_site_identity'),
    ]

    operations = [
        migrations.RunPython(keep_voxeling_identity, migrations.RunPython.noop),
    ]
