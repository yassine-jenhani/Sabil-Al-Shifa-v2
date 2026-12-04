from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.api.controle import page_rapport
from app.deps import Conn, LimiteurDep, Maintenant
from app.schemas.acces import CodeIn
from app.security.acces import Medecin, SessionDep, adresse
from app.services import medecin as service
from app.services.acces import code_valide
from app.services.erreurs import Refuse, TropDEssais
from app.web import gabarits

router = APIRouter(tags=["médecin"])
CODE_REFUSE = "Code invalide, expiré ou retiré. Demandez un nouveau code au patient."


@router.get("/api/medecin/patients")
def patients_du_medecin(medecin_id: Medecin, conn: Conn, maintenant: Maintenant) -> dict:
    return service.tableau(conn, medecin_id, maintenant)


@router.post("/api/medecin/ajouter-patient")
def ajouter_patient(c: CodeIn, medecin_id: Medecin, request: Request, conn: Conn, limiteur: LimiteurDep,
                    maintenant: Maintenant) -> dict:
    cle = f"code-medecin:{adresse(request)}"
    if limiteur.bloque(cle, maintenant):
        raise TropDEssais("Trop d'essais. Réessayez dans 15 minutes.")
    try:
        pid = service.ajouter_patient(conn, medecin_id, c.code, maintenant)
    except Refuse:
        limiteur.echec(cle, maintenant)
        raise Refuse(CODE_REFUSE) from None
    return {"ok": True, "patient_id": pid}


@router.get("/medecin", response_class=HTMLResponse)
def espace_medecin(request: Request, sess: SessionDep):
    if sess and sess.role == "medecin":
        return RedirectResponse("/medecin/tableau", status_code=303)
    return gabarits.TemplateResponse(request, "medecin.html", {"titre": "Shifa AI, espace médecin", "large": True})


@router.post("/medecin/rapport", response_class=HTMLResponse)
def rapport_par_code(request: Request, code: Annotated[str, Form(min_length=6, max_length=20)], conn: Conn,
                     limiteur: LimiteurDep, maintenant: Maintenant):
    """Sans compte : le code du patient ouvre son rapport, en lecture seule (pas de question au carnet)."""
    cle = f"code-medecin:{adresse(request)}"
    erreur = None
    if limiteur.bloque(cle, maintenant):
        erreur = "Trop d'essais. Réessayez dans 15 minutes."
    else:
        try:
            trouve = code_valide(conn, code, "medecin", maintenant)
        except Refuse:
            limiteur.echec(cle, maintenant)
            erreur = CODE_REFUSE
    if erreur:
        return gabarits.TemplateResponse(request, "medecin.html", {"titre": "Shifa AI, espace médecin", "large": True,
                                                                   "erreur": erreur}, status_code=403)
    return page_rapport(request, conn, trouve.patient_id, 14, maintenant, ("/medecin", "Espace médecin"),
                        question_possible=False)


@router.get("/medecin/tableau", response_class=HTMLResponse)
def tableau_medecin(request: Request, sess: SessionDep):
    if not sess or sess.role != "medecin":
        return RedirectResponse("/medecin/connexion", status_code=303)
    return gabarits.TemplateResponse(request, "medecin_tableau.html", {"titre": "Shifa AI, mes patients", "large": True})


@router.get("/medecin/patient/{pid}", response_class=HTMLResponse)
def patient_du_medecin(pid: int, request: Request, sess: SessionDep, conn: Conn, maintenant: Maintenant):
    if not sess or sess.role != "medecin":
        return RedirectResponse("/medecin/connexion", status_code=303)
    service.verifier_acces(conn, sess.ref_id, pid, maintenant)
    return page_rapport(request, conn, pid, 14, maintenant, ("/medecin/tableau", "Mes patients"), question_possible=True)
