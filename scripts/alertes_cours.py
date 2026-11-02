"""Alertes de cours : notifie via ntfy quand une ligne passe sous son seuil.

Lancé par .github/workflows/alertes-cours.yml. Purement factuel : le message
donne le cours et le seuil, jamais de recommandation.

Une alerte ne se déclenche qu'au franchissement (passage au-dessus -> sous le
seuil). Elle se réarme quand le cours repasse au-dessus. L'état est gardé dans
alertes.json (champ sous_le_seuil), commité par le workflow quand il change.
"""

import json
import os
import sys
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

CONFIG = os.path.join(os.path.dirname(__file__), "..", "alertes.json")
YAHOO = "https://query1.finance.yahoo.com/v8/finance/chart/{}?interval=1d&range=1d"


def fr(n):
    return f"{n:,.2f}".replace(",", " ").replace(".", ",")


def cours(alerte):
    req = urllib.request.Request(YAHOO.format(alerte["symbol"]), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        meta = json.load(r)["chart"]["result"][0]["meta"]
    nom = meta.get("longName") or meta.get("shortName") or ""
    if alerte["nom_attendu"] not in nom or "Screened" in nom or meta.get("currency") != "EUR":
        raise ValueError(f"cotation inattendue pour {alerte['symbol']} : {nom} ({meta.get('currency')})")
    heure = datetime.fromtimestamp(meta["regularMarketTime"], ZoneInfo("Europe/Paris"))
    return meta["regularMarketPrice"], heure


def notifier(topic, titre, message):
    req = urllib.request.Request(
        f"https://ntfy.sh/{topic}",
        data=message.encode("utf-8"),
        headers={"Title": titre.encode("utf-8"), "Tags": "chart_with_downwards_trend", "Priority": "high"},
    )
    urllib.request.urlopen(req, timeout=20)


def main():
    topic = os.environ.get("NTFY_TOPIC")
    test = os.environ.get("TEST_NOTIF") == "true"
    if not topic:
        sys.exit("NTFY_TOPIC manquant")

    with open(CONFIG, encoding="utf-8") as f:
        config = json.load(f)

    erreurs = 0
    for a in config["alertes"]:
        try:
            prix, heure = cours(a)
        except Exception as e:
            print(f"{a['symbol']} : {e}")
            erreurs += 1
            continue
        sous = prix < a["seuil_bas_eur"]
        print(f"{a['symbol']} : {prix} € à {heure:%d/%m %H:%M} (seuil {a['seuil_bas_eur']} €) -> {'sous' if sous else 'au-dessus'}")
        if sous and not a["sous_le_seuil"]:
            notifier(
                topic,
                f"Moulaga : {a['label']} sous {fr(a['seuil_bas_eur'])} €",
                f"{a['label']} ({a['isin']}) à {fr(prix)} €, sous ton seuil de {fr(a['seuil_bas_eur'])} € (cours de {heure:%Hh%M}).",
            )
        a["sous_le_seuil"] = sous

    if test:
        notifier(topic, "Moulaga : test", "Les alertes de cours fonctionnent. Tu seras prévenue ici si une ligne passe sous son seuil.")

    with open(CONFIG, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
        f.write("\n")

    if erreurs == len(config["alertes"]):
        sys.exit("aucune cotation récupérée")


if __name__ == "__main__":
    main()
