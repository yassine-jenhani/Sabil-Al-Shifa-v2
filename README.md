# Sabil Al Shifa : Shifa AI (v2)

Le carnet du diabète qui rappelle, écoute et prépare le contrôle. Pour le patient, son proche et son médecin,
en français et en tunisien. HackNHeal 2026, track 2 (diabète), axes A et B.

> Données fictives uniquement. Shifa AI ne pose aucun diagnostic, ne calcule aucune dose et ne modifie aucun
> traitement : il recopie, rappelle, compte et prépare ce que le médecin regardera.

## Ce que fait l'application

| Pour qui | Ce qu'il fait |
| --- | --- |
| Patient | Photographie son lecteur (l'IA recopie l'écran, il confirme), reçoit ses rappels de prises et de mesures, parle en tunisien (l'IA transcrit et traduit), pose une question (réponse tirée d'une fiche relue par un médecin, jamais rédigée par l'IA). |
| Proche | Suit la journée du patient avec le code que celui-ci lui a donné ; reçoit les alertes (valeur basse, prise non confirmée, mesures manquantes, contrôle demain). Si le patient n'a pas de smartphone, il saisit à sa place : tout ce qu'il saisit est marqué « saisi par le proche ». |
| Médecin | Ouvre le rapport du contrôle : points à vérifier, tableau des 3 jours avant le contrôle, évolution, malaises, prises déclarées, réponses et questions du patient. Il ne voit que les patients qui lui ont donné un code (30 jours, révocable). |

## Démarrer

Python 3.11 ou plus.

```bash
python -m venv .venv
source .venv/bin/activate            # Windows : .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env                 # puis, pour l'IA : SHIFA_GEMINI_API_KEY=...
python -m scripts.seed               # données de démonstration fictives
uvicorn app.main:app --reload        # http://localhost:8000
```

Sans clé Gemini, tout fonctionne sauf l'IA, qui répond « illisible » (jamais un chiffre inventé).
Pour une démonstration avec liens directs sans connexion : `SHIFA_DEMO=true` (et la documentation de l'API
s'ouvre sur `/docs`). À ne jamais activer en dehors d'une démonstration.

### Comptes de démonstration (fictifs)

| Qui | Identifiants |
| --- | --- |
| Am Hédi, 70 ans, contrôle demain | téléphone `20000001`, code `482913` |
| Sarra, 34 ans, type 1 | téléphone `20000002`, code `736251` |
| Lalla Fatma, 78 ans, téléphone à touches | téléphone `20000003`, code `915372` |
| Son fils (proche gestionnaire) | `/aidant`, code `PROCHE2026` |
| Médecin | `medecin@demo.invalid`, mot de passe `demo-shifa-2026` |

### Vérifier l'IA avant la démo

```bash
python -m scripts.verifier_ia modeles               # modèles accessibles avec la clé
python -m scripts.verifier_ia lecteur photo.jpg
python -m scripts.verifier_ia feuille photo.jpg
python -m scripts.verifier_ia ordonnance photo.jpg  # ordonnance FICTIVE
python -m scripts.verifier_ia voix message.webm
python -m scripts.verifier_ia fiches                # jeu de questions, pièges compris
python -m eval.evaluer                              # précision de lecture sur eval/photos
```

## Tests et qualité

```bash
pytest          # 198 tests : règles, services, API, accès, sécurité des pages
ruff check .    # erreurs, imports, pièges courants, règles de sécurité (bandit)
```

Les tests utilisent une fausse IA, une base temporaire et une horloge fixe : aucune clé, aucun réseau.

## Organisation

```
app/
  domain/       règles pures (aucune base, aucun HTTP) : carnet, plan, contrôle, alertes, fiches, textes fixes
  repository/   SQLite : une connexion par requête, transactions, schéma versionné
  services/     cas d'usage (mesurer, lire le papier, préparer le contrôle...) ; erreurs métier typées
  ia/           l'IA derrière une interface : Gemini en production, IA « indisponible » sans clé, fausse IA en test
  security/     hachage, sessions, contrôle d'accès par route, limitation des essais, fichiers reçus, en-têtes
  schemas/      entrées validées (pydantic)
  api/          routes HTTP : lire la requête, vérifier l'accès, appeler un service
  web/          gabarits Jinja2 et fichiers statiques (aucun script en ligne)
scripts/        seed (données fictives), verifier_ia
eval/           jeux d'évaluation de l'IA (photos du lecteur, questions des patients)
data/           relectures des fiches par un médecin (nom et date)
docs/           architecture et choix de conception
```

Détails : [docs/architecture.md](docs/architecture.md). Tester pas à pas, sur l'ordinateur et sur le téléphone :
[docs/tester.md](docs/tester.md).

## Configuration

Toutes les variables commencent par `SHIFA_` (voir `.env.example`). Les plus importantes :

| Variable | Défaut | Rôle |
| --- | --- | --- |
| `SHIFA_DEMO` | `false` | liens directs sans connexion (démonstration seulement) |
| `SHIFA_GEMINI_API_KEY` | vide | clé Google AI Studio |
| `SHIFA_EXIGER_RELECTURE` | `true` | une fiche n'est montrée qu'après relecture par un médecin |
| `SHIFA_COOKIE_SECURE` | `false` | à mettre à `true` derrière HTTPS |
| `SHIFA_DB_PATH` | `shifa.db` | base SQLite |

Ne jamais versionner `.env`, la base, ni `vapid_prive.pem` (clé privée des notifications, créée au premier
lancement) : ils sont dans `.gitignore`.
