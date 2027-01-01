"""Envoi vers Slack ou Discord. L'URL vient de l'environnement et n'est jamais journalisée."""

import json
import logging
import os
import urllib.request

log = logging.getLogger(__name__)


def send_alert(message: str) -> bool:
    url = os.environ.get("ALERT_WEBHOOK_URL")
    if not url:
        log.warning("Alerte (aucun webhook configuré) : %s", message)
        return False
    field = "content" if "discord.com" in url else "text"
    try:
        request = urllib.request.Request(
            url,
            data=json.dumps({field: message[:1_900]}).encode(),
            headers={"Content-Type": "application/json", "User-Agent": "data-quality-platform"},
        )
        with urllib.request.urlopen(request, timeout=10):
            return True
    except Exception as exc:  # une alerte ratée ne doit pas masquer l'échec qualité
        log.error("Envoi de l'alerte impossible (%s)", type(exc).__name__)
        return False
