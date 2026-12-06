# Veille finance perso — règles de l'automatisation

Ce repo est le support d'une routine Claude Code (cloud, cron hebdomadaire dimanche 20h Paris) qui régénère `index.html`. Ce fichier documente la démarche pour qu'elle reste cohérente si la routine est un jour modifiée ou reprise.

## Contrainte non négociable

Ne jamais calculer, suggérer ou recommander un prix d'ordre, une allocation, un achat/vente, ou toute décision d'investissement. Rapporter des faits uniquement (prix, variations, actualités sourcées, dates de calendrier). Jamais de formulation type "tu devrais" / "le bon moment pour" / "je recommande". La décision reste entièrement manuelle, chez l'utilisatrice.

## Portefeuille suivi

- **ETF larges PEA** — seuil ±7 % : Amundi PEA S&P 500 (FR0011871128), Amundi MSCI World (LU1681043599), Amundi Stoxx Europe Select Dividend (LU1812092168)
- **Actions PEA** — seuil ±10 % : Danone (BN), Sanofi (SAN), Stellantis (STLAP/STLA)
- **Crypto** — seuil ±15 %, en EUR directement (BTC/EUR, ETH/EUR via CoinGecko/Kraken ou équivalent — jamais de conversion manuelle depuis l'USD)
- **Fonds ERES** (PER-I Libre / PEI) — vérifiés mensuellement seulement (~28 jours), pas de seuil car valorisation non quotidienne : ERES Sélection Monétaire P (QS0009118421, sur PER-I Libre et PEI), ERES Sélection S&P 500 P (QS0009118918, PEI), ERES Sycomore Europe Eco (QS0009133891, PEI)

## Étapes à chaque exécution

1. Lire `last-snapshot.json` (référence de la semaine précédente)
2. Chercher les prix actuels des ETF/actions (EUR) et crypto (EUR directement)
3. Comparer aux seuils ci-dessus, marquer "SEUIL FRANCHI" si dépassé
4. Repérer 1-2 valeurs tendance liées à la diversification hors marchés US — factuel seulement, jamais une suggestion d'achat
5. Vérifier `eres_last_checked` dans `last-snapshot.json` — ne rechercher les valeurs ERES que si ≥28 jours se sont écoulés ; sinon garder les dernières valeurs affichées avec leur date
6. Chercher l'actu des 7 derniers jours : macro (BCE/Fed, inflation), sectoriel (Sanofi, Danone, Stellantis, S&P 500/MSCI World), crypto
7. Chercher le calendrier des prochaines échéances connues (résultats trimestriels, réunions BCE/Fed, publications CPI)
8. Pour Danone/Sanofi/Stellantis : rapporter les fondamentaux (P/E, croissance du CA, marges, consensus analystes attribué avec cible de prix) — jamais de note de synthèse (voir contrainte non négociable)
8bis. Pour les 3 ETF larges PEA (Amundi S&P 500, Amundi MSCI World, Amundi Stoxx Europe Select Dividend) : rapporter les métriques propres aux ETF — TER (frais annuels), P/E moyen pondéré de l'indice sous-jacent répliqué, écart de suivi (tracking difference) vs l'indice — toujours attribué à la source ; si une donnée ne bouge pas semaine après semaine (TER notamment), elle peut être reconduite sans nouvelle recherche tant que la source reste valide. Jamais de note de synthèse ni de comparaison "meilleur ETF".
9. Pour Danone/Sanofi/Stellantis + BTC/ETH : rapporter les métriques de risque (volatilité historique, bêta rapporté, max drawdown si trouvable) — jamais de note "faible/élevé"
10. Pour Danone/Sanofi/Stellantis + BTC/ETH : rapporter les faits techniques (prix vs moyennes mobiles 50/200j, RSI/MACD avec seuils conventionnels cités comme définitions, niveaux de support/résistance) — jamais de signal Bullish/Bearish
11. Régénérer `index.html` en conservant le CSS et la structure existants — ne remplacer que le contenu des sections (bandeau date, stats, seuils, fondamentaux actions, fondamentaux ETF, risque, technique/charts, fonds ERES, valeur tendance, actualité, calendrier, footer)
12. Écrire l'archive datée `veille/YYYY-MM-DD.md`
13. Mettre à jour `last-snapshot.json` (prix relevés + `eres_last_checked`)
14. Committer et pousser sur `main`, message `Veille hebdo YYYY-MM-DD`

## Alertes de cours (indépendantes de la routine)

`.github/workflows/alertes-cours.yml` lance `scripts/alertes_cours.py` toutes les heures en séance + après la clôture (GitHub Actions, sans Claude). GitHub n'exécute en pratique qu'une partie de ces lancements (2-3 par jour constatés début novembre 2026) : le script compare donc au seuil le plus bas des deux dernières séances, pas seulement le dernier cours. Seuils dans `alertes.json`, notification sur le téléphone via ntfy (topic dans le secret GitHub `NTFY_TOPIC`, à ne jamais écrire dans le repo public). La routine hebdo ne doit pas modifier `alertes.json`, `scripts/` ni `.github/` ; le workflow y commite lui-même le champ `sous_le_seuil` quand un seuil est franchi.

## Historique / décisions

- **06.12.2026** — Le repo était repassé en privé, ce qui a coupé GitHub Pages (404 sur gowya.github.io/moulaga, forfait gratuit : Pages refusé sur repo privé). Remis en public et Pages réactivé sur `main` à la racine. La routine cloud arrivait pourtant à committer en privé : la contrainte d'accès du 28.07 semble levée, seul Pages impose le public. Ne pas repasser en privé sans forfait GitHub payant ou autre hébergement.
- **06.12.2026** — Historique réécrit (force-push) : plus aucun commit ne porte l'identité réelle de l'utilisatrice, tous ses commits sont passés sous `gowya <gowya@users.noreply.github.com>`. Règle absolue : aucune info perso (nom, email, etc.) dans un commit ou un fichier de ce repo public. Vérifier `git config user.name` / `user.email` avant de committer.

- **10.11.2026** — Alertes de cours : GitHub ne lançait que 2-3 vérifications par jour au lieu d'une par heure. Le S&P 500 PEA est passé sous 58 € en séance les 05 et 06/11 sans alerte (clôtures au-dessus), et l'alerte MSCI World n'est partie que le 05/11 au soir. Le script compare désormais le plus bas des deux dernières séances au seuil, et les crons ont été décalés hors du début d'heure.

- **06.10.2026** — Ajout d'une sous-section "Fondamentaux ETF" (étape 8bis) suite à une question de l'utilisatrice : les 3 ETF larges PEA n'avaient jusqu'ici que leur prix/seuil (section Seuils), aucune métrique propre type ETF (TER, P/E de l'indice sous-jacent, tracking difference) — absence volontaire au départ car le P/E/CA/marges/consensus analystes de l'étape 8 ne s'appliquent qu'à des actions individuelles, mais rien n'empêchait d'ajouter les métriques pertinentes pour un ETF. Section ajoutée dans `index.html` (sous Fondamentaux) et dans l'étape 11.
- **28.07.2026** — Repo rendu public : contournement d'un problème d'accès de l'app GitHub pour les routines cloud (aucune installation trouvée donnant accès aux repos privés sur ce compte à l'époque). À repasser en privé si le problème est résolu côté Anthropic — attention, Pages nécessite alors un forfait GitHub payant sur repo privé.
- **28.07.2026** — `robots.txt` + balise `noindex` ajoutés pour limiter l'indexation par les moteurs de recherche malgré la visibilité publique.
- **28.07.2026** — Le tout premier commit avait été fait par erreur avec l'identité git réelle de l'utilisatrice (nom + email personnel) ; les commits suivants utilisent une identité générique (`gowya`). Corrigé le 06.12.2026 par réécriture de l'historique.
