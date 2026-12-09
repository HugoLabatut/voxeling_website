"""
-> Gestionara - workflow.py
-> Page validation workflow
-> Copyright (c) Voxeling. All rights reserved.
"""

from django.utils import timezone

from .models import Page, SiteSettings

# Validation workflow groups (only when enabled in the settings)
REVIEWER_GROUP = "Reviewer"
PUBLISHER_GROUP = "Publisher"

Status = Page.Status

LIVE_STATUSES = (Status.PUBLISHED, Status.SCHEDULED)

def in_group(user, name):
    return user.groups.filter(name=name).exists()

def can_publish(user, site_settings=None):
    site_settings = site_settings or SiteSettings.load()
    return (
        not site_settings.validation_enabled
        or user.is_staff
        or in_group(user, PUBLISHER_GROUP)
    )

def can_review(user, site_settings=None):
    site_settings = site_settings or SiteSettings.load()
    return (
        can_publish(user, site_settings)
        or in_group(user, REVIEWER_GROUP)
    )

def can_edit(user, page):
    # With the workflow on, a live page can't be edited without a publisher
    return page.status not in LIVE_STATUSES or can_publish(user)

def transition_error(page, target, user, published_at=None):
    """Returns an error message, or None if the status change is allowed."""
    site_settings = SiteSettings.load()

    if target not in Status.values:
        return "Statut inconnu."
    if target == page.status:
        return "La page a déjà ce statut."

    if target == Status.REVIEW:
        if page.status != Status.DRAFT:
            return "Seul un brouillon peut être envoyé en relecture."
        return None

    if target == Status.DRAFT:
        if page.status == Status.REVIEW:
            allowed = can_review(user, site_settings) or page.author_id == user.pk
        else:
            allowed = can_publish(user, site_settings)
        return None if allowed else "Vous n'avez pas le droit de repasser cette page en brouillon."

    if not can_publish(user, site_settings):
        return "La page doit être validée par un publieur."

    if target == Status.SCHEDULED:
        if published_at is None or published_at <= timezone.now():
            return "Indiquez une date de publication future."

    return None

def apply_transition(page, target, published_at=None):
    page.status = target
    if target == Status.PUBLISHED:
        page.published_at = timezone.now()
    elif target == Status.SCHEDULED:
        page.published_at = published_at
    elif target == Status.DRAFT:
        page.published_at = None
    page.save()
    return page
