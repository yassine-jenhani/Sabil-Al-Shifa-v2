# Tester Shifa AI soi-même

Shifa AI est une application web installable : le même serveur sert l'ordinateur (espace médecin) et le
téléphone (patient et proche). Il n'y a pas d'application à télécharger dans un magasin : sur le téléphone, on
ouvre l'adresse dans le navigateur, puis on l'installe sur l'écran d'accueil.

Toutes les données sont fictives. Ne saisissez jamais de vraie donnée de santé.

## 1. Installer et lancer sur l'ordinateur

Il faut Python 3.11 ou plus récent, et Git.

```bash
cd Sabil-Al-Shifa-v2
python -m venv .venv
```

Activer l'environnement :

| Système | Commande |
| --- | --- |
| Windows, PowerShell | `.venv\Scripts\Activate.ps1` (si c'est refusé : `Set-ExecutionPolicy -Scope Process Bypass`, puis recommencer) |
| Windows, invite de commandes | `.venv\Scripts\activate.bat` |
| macOS, Linux | `source .venv/bin/activate` |

Puis :

```bash
pip install -r requirements.txt -r requirements-dev.txt
pytest                         # doit afficher : 198 passed
```

Copier la configuration : `copy .env.example .env` (Windows) ou `cp .env.example .env` (macOS, Linux).
Pour que l'IA lise les photos et la voix, mettre la clé Google AI Studio dans `.env` :
`SHIFA_GEMINI_API_KEY=...`. Sans clé, tout le reste fonctionne, mais l'IA répond « illisible ».

```bash
python -m scripts.seed         # crée les patients fictifs ; NOTEZ le « code médecin » affiché
uvicorn app.main:app --reload  # puis ouvrir http://localhost:8000
```

Pour repartir de zéro : arrêter le serveur (Ctrl+C), supprimer `shifa.db`, relancer `python -m scripts.seed`.

## 2. Tester sur l'ordinateur

Un navigateur garde une seule connexion à la fois. Pour être patient et médecin en même temps, utilisez une
fenêtre normale pour l'un et une fenêtre de navigation privée (ou un autre navigateur) pour l'autre.

| Qui | Où | Identifiants |
| --- | --- | --- |
| Patient Am Hédi | `/connexion` | `20000001` / `482913` |
| Patiente Sarra | `/connexion` | `20000002` / `736251` |
| Proche de Lalla Fatma | `/aidant` | `PROCHE2026` |
| Médecin avec compte | `/medecin/connexion` | `medecin@demo.invalid` / `demo-shifa-2026` |
| Médecin sans compte | `/medecin` | le code médecin affiché par le seed |

À vérifier :

1. **Patient** : l'anneau « ma journée », toucher « C'est pris » sur une prise, les onglets Carnet, Mon plan et Proches.
   Dans Proches, créer un code pour un proche et un code pour le médecin.
2. **Photo du lecteur** (clé Gemini nécessaire) : « Mesurer maintenant » sur un rappel de mesure, puis
   « Photographier mon lecteur » et choisir une photo d'écran de lecteur ; vérifier
   la valeur proposée, la corriger si besoin, enregistrer.
3. **Médecin** : « Mes patients », ouvrir Am Hédi : les points à vérifier en tête, le tableau du contrôle,
   « Imprimer ». Ajouter un patient avec un code créé à l'étape 1.
4. **Proche** : sur `/aidant`, le code `PROCHE2026` ouvre la journée de Lalla Fatma ; saisir une mesure à sa
   place, puis ouvrir son rapport côté médecin : la mesure porte « • » (saisie par le proche).
5. **Comptes** : créer un compte sur `/inscription`, puis un compte pour un proche sans smartphone sur
   `/inscription-proche`.
6. **Sécurité** : connecté comme Am Hédi, ouvrir `/app/3` (Sarra) : on est renvoyé vers la connexion.
   Taper 5 fois un mauvais code secret : la connexion est bloquée 15 minutes.

## 3. Tester sur le téléphone

### Option rapide : même Wi-Fi (sans installation, sans notifications, sans micro)

1. Lancer le serveur ouvert au réseau local : `uvicorn app.main:app --host 0.0.0.0 --port 8000`.
2. Trouver l'adresse de l'ordinateur : `ipconfig` (Windows, ligne « Adresse IPv4 ») ou `ipconfig getifaddr en0`
   (macOS). Par exemple `192.168.1.20`.
3. Sur le téléphone, connecté au même Wi-Fi, ouvrir `http://192.168.1.20:8000`. Si Windows demande
   l'autorisation du pare-feu, l'accepter pour les réseaux privés.

Sans HTTPS, le navigateur bloque l'installation, les notifications et le micro. Les photos marchent.

### Option complète : un tunnel HTTPS (recommandée)

1. Installer `cloudflared` : `winget install --id Cloudflare.cloudflared` (Windows) ou
   `brew install cloudflared` (macOS).
2. Lancer le serveur normalement : `uvicorn app.main:app`.
3. Dans un second terminal : `cloudflared tunnel --url http://localhost:8000`. Il affiche une adresse
   `https://...trycloudflare.com`.
4. Ouvrir cette adresse sur le téléphone : Chrome sur Android, Safari sur iPhone.

À vérifier sur le téléphone :

1. **Installer** : bouton « Installer l'application » sur l'accueil (Android) ; sur iPhone, Partager puis
   « Sur l'écran d'accueil ». L'icône Shifa AI apparaît et s'ouvre en plein écran.
2. **Photo** : « Mesurer maintenant », puis « Photographier mon lecteur » ouvre l'appareil photo.
3. **Voix** : « Parler à Shifa AI », autoriser le micro, parler en tunisien ou en français.
4. **Notifications** : « Activer les notifications ». Un rappel arrive tout seul dans la minute quand une prise
   ou une mesure est due et pas encore faite (par exemple la metformine de 8 h d'Am Hédi, entre 8 h et 11 h).
   Côté proche, l'alerte « prise non confirmée » arrive une heure après l'heure prévue.
   Sur iPhone, les notifications ne marchent qu'une fois l'application installée (iOS 16.4 ou plus récent).

L'adresse du tunnel est publique tant qu'il tourne : n'y mettez que des données fictives et arrêtez-le
(Ctrl+C) après le test.

## 4. Problèmes fréquents

| Problème | Solution |
| --- | --- |
| `Address already in use` | Un autre serveur tourne : l'arrêter, ou utiliser `--port 8001`. |
| Le seed refuse de démarrer | La base existe déjà : supprimer `shifa.db`. |
| La photo revient « illisible » | Pas de clé Gemini, ou photo floue. Vérifier la clé : `python -m scripts.verifier_ia modeles`. |
| Le téléphone n'ouvre pas la page | Même Wi-Fi ? Pare-feu ? Sinon, utiliser le tunnel. |
| « Le micro n'est pas disponible ici » | La page n'est pas en HTTPS : utiliser le tunnel. |
| On est connecté avec le mauvais compte | Se déconnecter, ou utiliser une fenêtre privée. |
