"""Pages HTML : accueil, connexion et inscription, application du patient, espace du proche."""
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.deps import Config, Conn
from app.security.acces import SessionDep
from app.services.patients import patient_ou_erreur
from app.web import gabarits

router = APIRouter(include_in_schema=False)

CHAMPS = {
    "connexion": [("telephone", "Numéro de téléphone", "tel", "tel"), ("pin", "Code secret (6 chiffres)", "password", "numeric")],
    "inscription": [("prenom", "Prénom", "text", "text"), ("annee_naissance", "Année de naissance", "number", "numeric"),
                    ("telephone", "Numéro de téléphone", "tel", "tel"),
                    ("pin", "Choisissez un code secret de 6 chiffres", "password", "numeric"),
                    ("pin2", "Retapez le code secret", "password", "numeric")],
    "inscription_proche": [("nom_proche", "Votre prénom (vous, le proche)", "text", "text"),
                           ("prenom", "Son prénom (le patient)", "text", "text"),
                           ("annee_naissance", "Son année de naissance", "number", "numeric"),
                           ("telephone", "Son numéro de téléphone (même à touches)", "tel", "tel"),
                           ("pin", "Choisissez ensemble un code secret de 6 chiffres", "password", "numeric"),
                           ("pin2", "Retapez le code secret", "password", "numeric"),
                           ("accord", "Mon proche est d'accord pour que je saisisse ses mesures et ses papiers",
                            "checkbox", "none")],
    "medecin_connexion": [("email", "Adresse e-mail", "email", "email"), ("mot_de_passe", "Mot de passe", "password", "text")],
    "medecin_inscription": [("nom", "Nom (ex. : Dr Ben Salah)", "text", "text"), ("specialite", "Spécialité", "text", "text"),
                            ("email", "Adresse e-mail", "email", "email"),
                            ("mot_de_passe", "Mot de passe (10 caractères au moins)", "password", "text")],
}
TITRES = {"connexion": ("Bon retour", "Entrez votre numéro et votre code secret."),
          "inscription": ("Créer mon compte", "Quelques informations, et votre carnet est prêt."),
          "inscription_proche": ("Le compte de mon proche", "Pour un patient sans smartphone. Faites-le ensemble : "
                                 "vous saisirez ensuite à sa place, depuis votre téléphone."),
          "medecin_connexion": ("Espace médecin", "Connectez-vous pour retrouver vos patients."),
          "medecin_inscription": ("Compte médecin", "Votre compte ne donne accès à aucun patient : chacun vous donne son code.")}
API = {"connexion": "/api/connexion", "inscription": "/api/inscription", "inscription_proche": "/api/inscription",
       "medecin_connexion": "/api/medecin/connexion", "medecin_inscription": "/api/medecin/inscription"}
BASCULE = {"connexion": ("/inscription", "Pas encore de compte ? Créer mon compte"),
           "inscription": ("/connexion", "J'ai déjà un compte : me connecter"),
           "inscription_proche": ("/aidant", "J'ai déjà un code de proche"),
           "medecin_connexion": ("/medecin/inscription", "Pas encore de compte médecin ? En créer un"),
           "medecin_inscription": ("/medecin/connexion", "J'ai déjà un compte : me connecter")}
AUTOCOMPLETION = {"telephone": "tel", "email": "email", "mot_de_passe": "current-password", "prenom": "given-name"}


def _page_auth(request: Request, sorte: str) -> HTMLResponse:
    inscrire, medecin = "inscription" in sorte, sorte.startswith("medecin")
    onglets = None if sorte == "inscription_proche" else {
        "patient": "/inscription" if inscrire else "/connexion",
        "medecin": "/medecin/inscription" if inscrire else "/medecin/connexion"}
    bouton = "Créer son compte" if sorte == "inscription_proche" else ("Créer mon compte" if inscrire else "Me connecter")
    return gabarits.TemplateResponse(request, "auth.html", {
        "titre": "Shifa AI", "manifeste": "/manifest/accueil", "large": True, "api": API[sorte], "champs": CHAMPS[sorte],
        "entete": TITRES[sorte][0], "sous_titre": TITRES[sorte][1], "bascule": BASCULE[sorte], "onglets": onglets,
        "medecin": medecin, "bouton": bouton, "autocompletion": AUTOCOMPLETION})


@router.get("/", response_class=HTMLResponse)
def accueil(request: Request) -> HTMLResponse:
    return gabarits.TemplateResponse(request, "accueil.html", {"titre": "Shifa AI", "manifeste": "/manifest/accueil",
                                                               "large": True})


def _route_auth(sorte: str):
    def page(request: Request) -> HTMLResponse:      # la sorte est fixée ici, jamais lue dans la requête
        return _page_auth(request, sorte)
    return page


for _chemin, _sorte in (("/connexion", "connexion"), ("/inscription", "inscription"),
                        ("/inscription-proche", "inscription_proche"), ("/medecin/connexion", "medecin_connexion"),
                        ("/medecin/inscription", "medecin_inscription")):
    router.add_api_route(_chemin, _route_auth(_sorte), methods=["GET"], response_class=HTMLResponse)


@router.get("/app/{pid}", response_class=HTMLResponse)
def page_du_patient(pid: int, request: Request, sess: SessionDep, conn: Conn, settings: Config):
    if not settings.demo and not (sess and sess.role == "patient" and sess.ref_id == pid):
        return RedirectResponse("/connexion", status_code=303)
    patient_ou_erreur(conn, pid)
    return gabarits.TemplateResponse(request, "patient.html", {"titre": "Shifa AI", "manifeste": f"/manifest/{pid}",
                                                               "pid": pid})


@router.get("/aidant", response_class=HTMLResponse)
def page_de_l_aidant(request: Request) -> HTMLResponse:
    return gabarits.TemplateResponse(request, "aidant.html", {"titre": "Shifa AI, espace proche",
                                                              "manifeste": "/manifest/aidant", "couleur": "#EEEAFB"})
