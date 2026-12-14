"""
-> Gestionara - signup.py
-> TaskActive module: waitlist anti-spam token and confirmation e-mail
-> Copyright (c) Voxeling. All rights reserved.
"""

import time

from django.core import signing
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.urls import reverse

# Same protection as the contact form (voxeling_main/forms.py), with the module's own salt:
# a signed timestamp, set when the block is displayed
TOKEN_SALT = "taskactive.liste_attente"
MIN_SECONDS = 3            # sent faster than this: a robot
MAX_AGE = 24 * 60 * 60     # page left open longer than this: reload it

# Without confirmation, an address is deleted after this delay (tasks.py)
UNCONFIRMED_DAYS = 7

# A confirmed address is kept this long after its confirmation, then deleted (tasks.py).
# The privacy policy announces it: change both together
CONFIRMED_DAYS = 183   # about 6 months


def fresh_token(now=None):
    return signing.dumps(int(now if now is not None else time.time()), salt=TOKEN_SALT)


def read_token(token):
    # Timestamp of the display, or None if the token is missing, forged or expired
    try:
        return signing.loads(token, salt=TOKEN_SALT, max_age=MAX_AGE)
    except signing.BadSignature:
        return None


def sent_too_fast(started, now=None):
    return (now if now is not None else time.time()) - started < MIN_SECONDS


def send_confirmation(request, entry):
    # Raises SMTPException, OSError or ValueError when the e-mail cannot be sent
    context = {
        "confirmation_url": request.build_absolute_uri(reverse("taskactive-site:confirmation", args=[entry.token])),
        "unsubscribe_url": request.build_absolute_uri(reverse("taskactive-site:desinscription", args=[entry.token])),
        "days": UNCONFIRMED_DAYS,
    }
    EmailMessage(
        subject="Confirmez votre inscription à la liste d'attente de TaskActive",
        body=render_to_string("taskactive/email_confirmation.txt", context),
        to=[entry.email],
    ).send(fail_silently=False)
