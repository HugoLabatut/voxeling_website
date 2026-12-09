"""
-> Gestionara - http.py
-> JSON HTTP client for platform APIs
-> Copyright (c) Voxeling. All rights reserved.
"""

import json
import logging
import random
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .errors import PlatformError

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 20
# Too many requests (429): retry after 1, 2 then 4 seconds
RETRY_DELAYS = (1, 2, 4)

def error_message(body):
    # Common formats: {"errors": [{"detail": ...}]}, {"error_description": ...}, {"message": ...}
    if not isinstance(body, dict):
        return ""
    errors = body.get("errors")
    if isinstance(errors, list):
        details = [str(error.get("detail") or error.get("code") or "") for error in errors if isinstance(error, dict)]
        return " ".join(detail for detail in details if detail)
    return str(body.get("error_description") or body.get("message") or body.get("error") or "")

def request_json(method, url, headers=None, json_body=None, form=None):
    # Returns the decoded body, or {} if empty
    headers = {"Accept": "application/json", **(headers or {})}
    data = None
    if json_body is not None:
        data = json.dumps(json_body).encode()
        headers["Content-Type"] = "application/json"
    elif form is not None:
        data = urlencode(form).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"

    for attempt in range(len(RETRY_DELAYS) + 1):
        request = Request(url, data=data, headers=headers, method=method)
        try:
            with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                content = response.read()
                return json.loads(content) if content else {}
        except HTTPError as error:
            content = error.read()
            try:
                body = json.loads(content) if content else None
            except ValueError:
                body = None
            if error.code == 429 and attempt < len(RETRY_DELAYS):
                time.sleep(RETRY_DELAYS[attempt] + random.random() / 2)
                continue
            logger.warning("Plateforme : %s %s a répondu %s", method, url, error.code)
            raise PlatformError(error_message(body) or f"La plateforme a répondu une erreur {error.code}.", status=error.code)
        except (URLError, TimeoutError) as error:
            logger.warning("Plateforme injoignable : %s %s (%s)", method, url, error)
            raise PlatformError("La plateforme ne répond pas : réessayez dans quelques minutes.")
        except ValueError:
            raise PlatformError("La plateforme a renvoyé une réponse illisible.")
    raise PlatformError("La plateforme reçoit trop de demandes : réessayez dans quelques minutes.", status=429)
