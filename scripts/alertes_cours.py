"""Alertes de cours : notifie via ntfy quand une ligne passe sous son seuil.

Lancé par .github/workflows/alertes-cours.yml. Purement factuel : le message
donne le cours et le seuil, jamais de recommandation.

GitHub Actions ne lance qu'une partie des exécutions planifiées (souvent 2 ou 3
par jour au lieu d'une par heure). Pour ne pas rater une baisse passagère entre
deux exécutions, le script compare au seuil le plus bas des deux dernières
séances (séance en cours comprise), et pas seulement le dernier cours.

Une alerte ne se déclenche qu'au franchissement (passage au-dessus -> sous le
seuil). Elle se réarme quand ni le dernier cours ni le plus bas des deux
dernières séances ne sont sous le seuil. L'état est gardé dans alertes.json
(champ sous_le_seuil), commité par le workflow quand il change.
"""

import json
import os
import sys
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

CONFIG = os.path.join(os.path.dirname(__file__), "..", "alertes.json")
YAHOO = "https://query1.finance.yahoo.com/v8/finance/chart/{}?interval=1d&range=5d"
PARIS = ZoneInfo("Europe/Paris")
SEANCES_SURVEILLEES = 2


def fr(n):
    return f"{n:,.2f}".replace(",", " ").replace(".", ",")


def cours(alerte):
    """Renvoie (dernier cours, heure du cours, [(date, plus bas)] des dernières séances)."""
    req = urllib.request.Request(YAHOO.format(alerte["symbol"]), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        result = json.load(r)["chart"]["result"][0]
    meta = result["meta"]
    nom = meta.get("longName") or meta.get("shortName") or ""
    if alerte["nom_attendu"] not in nom or "Screened" in nom or meta.get("currency") != "EUR":
        raise ValueError(f"cotation inattendue pour {alerte['symbol']} : {nom} ({meta.get('currency')})")
    heure = datetime.fromtimestamp(meta["regularMarketTime"], PARIS)

    bas = (result.get("indicators", {}).get("quote") or [{}])[0].get("low") or []
    seances = [
        (datetime.fromtimestamp(ts, PARIS).date(), low)
        for ts, low in zip(result.get("timestamp") or [], bas)
        if low is not None
    ][-SEANCES_SURVEILLEES:]
    # Plus bas de la séance en cours, s'il n'est pas encore dans les bougies journalières
    if meta.get("regularMarketDayLow") is not None and (not seances or seances[-1][0] < heure.date()):
        seances = (seances + [(heure.date(), meta["regularMarketDayLow"])])[-SEANCES_SURVEILLEES:]
    return meta["regularMarketPrice"], heure, seances


def notifier(topic, titre, message):
    req = urllib.request.Request(
        f"https://ntfy.sh/{topic}",
        data=message.encode("utf-8"),
        headers={"Title": titre.encode("utf-8"), "Tags": "chart_with_downwards_trend", "Priority": "high"},
    )
    urllib.request.urlopen(req, timeout=20)


def message_alerte(a, prix, heure, plus_bas, jour):
    seuil = fr(a["seuil_bas_eur"])
    if plus_bas < prix and plus_bas < a["seuil_bas_eur"]:
        quand = "aujourd'hui" if jour == heure.date() else f"le {jour:%d/%m}"
        return (
            f"{a['label']} ({a['isin']}) est descendu à {fr(plus_bas)} € {quand} (plus bas de séance), "
            f"sous ton seuil de {seuil} €. Dernier cours : {fr(prix)} € ({heure:%d/%m} à {heure:%Hh%M})."
        )
    return f"{a['label']} ({a['isin']}) à {fr(prix)} €, sous ton seuil de {seuil} € (cours de {heure:%Hh%M})."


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
            prix, heure, seances = cours(a)
        except Exception as e:
            print(f"{a['symbol']} : {e}")
            erreurs += 1
            continue
        jour, plus_bas = min(seances, key=lambda s: s[1]) if seances else (heure.date(), prix)
        sous = min(prix, plus_bas) < a["seuil_bas_eur"]
        print(
            f"{a['symbol']} : {prix} € à {heure:%d/%m %H:%M}, plus bas {plus_bas} € le {jour:%d/%m} "
            f"(seuil {a['seuil_bas_eur']} €) -> {'sous' if sous else 'au-dessus'}"
        )
        if sous and not a["sous_le_seuil"]:
            notifier(topic, f"Moulaga : {a['label']} sous {fr(a['seuil_bas_eur'])} €", message_alerte(a, prix, heure, plus_bas, jour))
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
