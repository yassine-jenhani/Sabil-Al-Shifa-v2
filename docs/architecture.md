# Architecture de Shifa AI (v2)

## Principe

L'IA lit, écoute et choisit ; Python calcule et décide ; le patient (ou son proche) confirme ; le médecin juge.
Aucun texte médical n'est écrit par l'IA : les consignes d'urgence, les alertes et les fiches sont des textes
fixes, et une fiche n'est montrée qu'après relecture par un médecin (nom et date dans `data/fiches_relecture.json`).

## Couches

```
 navigateur (patient, proche, médecin)
        │  HTTPS, cookie de session HttpOnly SameSite=Strict, ou en-tête X-Code-Proche
        ▼
 app/api        routes : lire la requête, vérifier l'accès (dépendance explicite), appeler un service
        │
 app/services   cas d'usage, sans HTTP ; lèvent des ErreurMetier (404, 403, 422...) traduites par main.py
        │  ┌───────────────┐
        ├──┤ app/ia        │  interface IA : GeminiIA | IAIndisponible | FausseIA (tests)
        │  └───────────────┘
        ▼
 app/domain     règles pures, testées seules : carnet, plan, contrôle, alertes, fiches, textes fixes
 app/repository SQLite : une connexion par requête (unité de travail), schéma versionné (PRAGMA user_version)
```

Une dépendance ne va que vers le bas. Le domaine ne connaît ni la base, ni HTTP, ni l'IA.

## Une requête, de bout en bout

Exemple : le patient confirme une valeur lue par l'IA.

1. `POST /mesures/{pid}` : pydantic valide le corps (`MesureIn` : moment connu, valeur bornée, heure ramenée à
   l'heure de Tunis).
2. `PatientEcriture` vérifie que la session est celle du patient `pid` (sinon 401 ou 403).
3. `get_conn` ouvre une connexion et une transaction (`Depends(scope="function")`), validée avant la réponse.
4. `services.mesures.enregistrer` convertit l'unité, refuse une valeur implausible, plafonne l'heure à
   maintenant, enregistre, et renvoie les consignes fixes (différentes si c'est le proche qui saisit).
5. Une erreur métier devient `{"detail": "..."}` avec le bon code HTTP ; la transaction est annulée.

## Qui peut faire quoi

| Route | Patient connecté (le sien) | Médecin lié par code | Proche (code) | Anonyme |
| --- | --- | --- | --- | --- |
| écrire : mesures, plan, prises, réponses, codes | oui | non (403) | via `/proche/*` | 401 |
| lire : carnet, contrôle, rapport, synthèse | oui | oui | sa vue `/aidant/alertes` | 401 |
| `/api/medecin/*`, `/medecin/tableau` | non | oui | non | 401 ou redirection |
| `/medecin/rapport` (formulaire avec code) | | | | rapport en lecture seule |

- Un compte médecin ne donne accès à aucun patient : chacun lui donne un code (30 jours, révocable).
- Le code du proche ne sert qu'aux routes `/proche/*` et `/aidant/*`, jamais aux routes du patient.
- Les essais ratés (connexion, code de proche, code médecin) sont limités : 5, puis blocage de 15 minutes.
- Mode démo (`SHIFA_DEMO=true`) : les routes du patient sont ouvertes. Désactivé par défaut.

## Sécurité

- Secrets hachés avec scrypt et sel ; comparaison en temps constant, y compris pour un identifiant inconnu.
- Session : jeton aléatoire, seule son empreinte SHA-256 est en base ; expire après 30 jours ; la déconnexion
  l'invalide côté serveur ; les sessions expirées sont refusées, puis effacées par la tâche de fond.
- Pages : politique de contenu stricte (`script-src 'self'`, aucun script ni gestionnaire en ligne), gabarits
  Jinja2 échappés, `X-Frame-Options: DENY`, `nosniff`, rien de médical en cache (`Cache-Control: no-store`).
- Requêtes d'un autre site : cookie `SameSite=Strict`, et refus de toute écriture dont l'en-tête `Origin` n'est pas
  le nôtre.
- Fichiers reçus : corps annoncé trop gros refusé avant lecture, puis taille bornée lue par morceaux, type vérifié sur les premiers octets ; rien n'est enregistré
  (ni photo, ni son), seulement les valeurs confirmées.
- Journaux : jamais de donnée de santé ; les erreurs de l'IA sont journalisées par type seulement.
- Documentation de l'API (`/docs`) servie seulement en mode démo.

## L'IA

| Tâche | Sortie imposée | Garde-fou |
| --- | --- | --- |
| Lire le lecteur | `Lecture` (valeur, unité, LO/HI, confiance) | `verifier_lecture` ; doute = à confirmer ; panne = « illisible » |
| Lire la feuille du contrôle | `FeuilleLue` (cases recopiées) | chaque ligne cochée par le patient ; doublons et cases futures ignorés |
| Lire l'ordonnance | `OrdonnanceLue` (noms et moments écrits) | aucune dose calculée ; plan à confirmer |
| Écouter (tunisien, français) | `VoixComprise` | signes graves repérés par une règle Python, texte fixe |
| Comprendre une question sur le carnet | `Question` (intention) | Python calcule la réponse et cite les mesures |
| Choisir une fiche | `ChoixFiche` | filtre des questions de dose avant l'IA ; texte de la fiche, jamais de l'IA |
| Rédiger une synthèse | texte | gardée seulement si chaque chiffre est dans les faits calculés |

Sans clé, `IAIndisponible` répond « illisible » ou « inaudible ». Les tests utilisent une fausse IA.

## Données

SQLite, schéma dans `app/repository/database.py` (migrations numérotées). Tables principales : `patient`,
`mesure` (avec `saisi_par` et `source_heure`), `plan`, `prise`, `code_acces` (empreinte seulement),
`question`, `reponse_controle`, `compte_patient`, `medecin`, `lien_medecin`, `session`, `abonnement_push`,
`envoi_push`. L'heure est toujours l'heure locale du patient (Africa/Tunis), quel que soit le fuseau du serveur.

## Notifications

Une tâche de fond passe chaque minute : pour chaque patient abonné, `domain.notifications.a_envoyer` dit ce qui
est dû (rappels du patient, alertes du proche) ; chaque notification part une seule fois (table `envoi_push`).
Un abonnement expiré est supprimé ; un proche dont le code est retiré ne reçoit plus rien.

## Depuis la v1 (backend v11)

Toutes les fonctions de la v1 sont reprises (mêmes adresses d'API, sauf `/lire-photo/{pid}` et `/mesures/{pid}`
qui prennent maintenant le patient dans le chemin). Ce qui change :

| v1 | v2 |
| --- | --- |
| une seule connexion SQLite partagée et un verrou global | une connexion par requête, transaction validée avant la réponse |
| contrôle d'accès par une liste de chemins dans un middleware | une dépendance explicite sur chaque route |
| scripts dans les pages (`<script>` en ligne) | fichiers statiques, politique de contenu stricte |
| HTML construit à la main en Python | gabarits Jinja2 échappés automatiquement |
| fonctions IA passées une à une | une interface `IA` (Gemini, indisponible, fausse IA) |
| code de proche sans limite d'essais | 5 essais puis blocage, par adresse |
| heure du serveur | heure de Tunis, quel que soit le serveur |
| type de fichier déclaré par le navigateur | type vérifié sur les octets, taille bornée avant lecture |
| mode démo ouvert par défaut | mode démo fermé par défaut |

## Limites connues

- Limitation des essais en mémoire : suffisante pour un seul processus ; à déplacer dans un stockage partagé
  si l'on en lance plusieurs.
- SQLite convient à la démonstration et à un petit déploiement ; PostgreSQL ensuite (seul `repository/` change).
- Le code du proche est gardé sur son téléphone (stockage local du navigateur) pour qu'il n'ait pas à le retaper.
