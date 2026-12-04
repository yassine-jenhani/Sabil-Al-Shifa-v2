"""Données de démonstration FICTIVES (hackathon). Aucune vraie donnée de santé.
- Hédi : 14 jours de mesures, insuline le soir.
- Am Hédi, 70 ans : contrôle demain, cycle presque complet, prises, malaise, réponses, une aidante (sa fille).
- Sarra, 34 ans : type 1, mesures tous les jours, affichage standard.
- Lalla Fatma, 78 ans, téléphone à touches : son fils saisit pour elle (proche gestionnaire).
Lancer : python -m scripts.seed"""
import random
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from app.domain.aidant import empreinte, nouveau_code
from app.domain.plan import Plan, Prise, cle_prise
from app.repository import acces as depot_acces
from app.repository import comptes as depot_comptes
from app.repository import mesures as depot_mesures
from app.repository import patients as depot_patients
from app.repository import plans as depot_plans
from app.repository import questions as depot_questions
from app.repository.mesures import NouvelleMesure
from app.schemas.patients import ProfilIn
from app.security.hachage import hacher
from app.services.patients import mettre_a_jour_profil

CODE_PROCHE_DEMO = "PROCHE2026"     # code fixe pour une démo reproductible ; les vrais codes sont tirés au hasard
COMPTES_PATIENTS = {"am_hedi": ("20000001", "482913"), "sarra": ("20000002", "736251"),
                    "lalla_fatma": ("20000003", "915372")}
COMPTE_MEDECIN = ("Dr Démo", "medecin@demo.invalid", "demo-shifa-2026", "Médecine générale")


def _a(jour: date, h: int, mi: int) -> datetime:
    return datetime.combine(jour, time(h, mi))


def _mesure(conn, pid, quand, mg, moment, **kw) -> int:
    return depot_mesures.ajouter(conn, pid, NouvelleMesure(date=quand, mg=mg, moment=moment, **kw))


def _prises_declarees(conn, pid, plan: Plan, debut: date, maintenant: datetime, rnd, taux_oubli: float, par: str,
                      toutes_les_heures: bool = False) -> None:
    j = debut
    while j <= maintenant.date():
        for pr in plan.prises:
            for h in pr.heures if toutes_les_heures else pr.heures[:1]:
                if _a(j, *map(int, h.split(":"))) <= maintenant and rnd.random() > taux_oubli:
                    depot_plans.noter_prise(conn, pid, cle_prise(pr.code, j, h), "pris", par, maintenant)
        j += timedelta(days=1)


def semer_hedi(conn: sqlite3.Connection, maintenant: datetime) -> int:
    rnd = random.Random(7)
    pid = depot_patients.creer(conn, "Hédi (fictif)", maintenant, "g/L", {"insuline", "autres_comprimes"})
    for j in range(1, 15):
        jour = (maintenant - timedelta(days=j)).date()
        _mesure(conn, pid, _a(jour, 7, 15), 145 + rnd.randint(0, 25), "a_jeun")
        _mesure(conn, pid, _a(jour, 14, 10), 105 + rnd.randint(0, 30), "avant_repas")
        _mesure(conn, pid, _a(jour, 21, 20), 150 + rnd.randint(0, 55), "apres_repas")
    _mesure(conn, pid, _a((maintenant - timedelta(days=3)).date(), 3, 0), 52, "nuit", symptomes=True)
    _mesure(conn, pid, _a((maintenant - timedelta(days=5)).date(), 16, 30), 66, "avant_repas", contexte=("repas_saute",))
    mettre_a_jour_profil(conn, pid, ProfilIn(type_diabete="type2", objectif="standard"))
    depot_patients.noter_suivi(conn, pid, "hba1c", (maintenant - timedelta(days=150)).date())     # à prévoir
    depot_patients.noter_suivi(conn, pid, "fond_oeil", (maintenant - timedelta(days=240)).date())  # à jour
    return pid


def semer_am_hedi(conn: sqlite3.Connection, maintenant: datetime) -> tuple[int, str]:
    rnd = random.Random(11)
    aujourdhui = maintenant.date()
    controle = aujourdhui + timedelta(days=1)
    precedent = controle - timedelta(days=91)
    pid = depot_patients.creer(conn, "Am Hédi (fictif)", maintenant, "g/L", {"insuline", "autres_comprimes"})
    mettre_a_jour_profil(conn, pid, ProfilIn(type_diabete="type2", objectif="allege",
                                             annee_naissance=maintenant.year - 70, vit_seul=True))
    plan = Plan(prises=[Prise("metformine_matin", "Metformine 850", ["08:00"], "1 comprimé au petit-déjeuner"),
                        Prise("insuline_soir", "Insuline lente", ["21:00"], "1 injection le soir, dose écrite par le médecin")],
                controles=[precedent, controle], depuis=precedent - timedelta(days=1), ramadan="deconseille_par_medecin")
    depot_plans.enregistrer(conn, pid, plan, maintenant)
    moments = ((7, 15, "a_jeun", None), (12, 40, "avant_repas", "dejeuner"), (15, 10, "apres_repas", "dejeuner"),
               (19, 35, "avant_repas", "diner"), (22, 5, "apres_repas", "diner"))

    def cycle(fin: date, base_mg: tuple[int, ...], sauter: set = frozenset()) -> None:
        for k in (3, 2, 1):
            j = fin - timedelta(days=k)
            for idx, (h, mi, moment, repas) in enumerate(moments):
                quand = _a(j, h, mi)
                if (k, idx) in sauter or quand > maintenant:
                    continue
                _mesure(conn, pid, quand, base_mg[idx] + rnd.randint(-12, 12), moment, repas=repas)

    cycle(precedent, (205, 150, 245, 160, 235))                     # il y a 3 mois : plus haut
    cycle(controle, (165, 128, 196, 132, 188), sauter={(2, 2)})      # maintenant : une case oubliée
    _mesure(conn, pid, maintenant - timedelta(days=20, hours=3), 61, "autre",
            contexte=("tremblements_sueurs", "repas_saute"), symptomes=True)
    _prises_declarees(conn, pid, plan, precedent, maintenant, rnd, 0.12, "patient")
    depot_questions.noter_reponses(conn, pid, controle, {
        "malaise": "oui", "aide_proche": "non", "pieds": "oui", "vue": "non", "souffle": "non", "urgences": "non",
        "nouveau_medicament": "non", "oublis": "ne_sait_pas", "jeune": "non"}, "patient")
    depot_patients.noter_suivi(conn, pid, "hba1c", precedent)
    depot_patients.noter_suivi(conn, pid, "fond_oeil", aujourdhui - timedelta(days=420))
    code = nouveau_code()
    depot_acces.ajouter(conn, pid, "aidant", "Sonia (fille, fictive)", empreinte(code), maintenant)
    return pid, code


def semer_sarra(conn: sqlite3.Connection, maintenant: datetime) -> int:
    rnd = random.Random(5)
    pid = depot_patients.creer(conn, "Sarra (fictive)", maintenant, "g/L", {"insuline"})
    mettre_a_jour_profil(conn, pid, ProfilIn(type_diabete="type1", objectif="standard",
                                             annee_naissance=maintenant.year - 34))
    plan = Plan(prises=[Prise("insuline_rapide_matin", "Insuline rapide", ["07:30"], "avant le petit-déjeuner, selon l'ordonnance"),
                        Prise("insuline_rapide_midi", "Insuline rapide", ["12:45"], "avant le déjeuner, selon l'ordonnance"),
                        Prise("insuline_rapide_soir", "Insuline rapide", ["19:45"], "avant le dîner, selon l'ordonnance"),
                        Prise("insuline_lente", "Insuline lente", ["22:00"], "au coucher, selon l'ordonnance")],
                controles=[maintenant.date() + timedelta(days=10)], depuis=maintenant.date() - timedelta(days=14),
                rythme_mesures="quotidien", ramadan="non_discute")
    depot_plans.enregistrer(conn, pid, plan, maintenant)
    for j in range(1, 8):
        jour = (maintenant - timedelta(days=j)).date()
        for h, moment, repas, mg in ((7, "a_jeun", None, 125), (12, "avant_repas", "dejeuner", 110),
                                     (19, "avant_repas", "diner", 140), (22, "coucher", None, 150)):
            _mesure(conn, pid, _a(jour, h, rnd.randint(0, 40)), mg + rnd.randint(-25, 35), moment, repas=repas)
    _prises_declarees(conn, pid, plan, maintenant.date() - timedelta(days=7), maintenant, rnd, 0.1, "patient")
    return pid


def semer_lalla_fatma(conn: sqlite3.Connection, maintenant: datetime) -> tuple[int, str]:
    rnd = random.Random(23)
    aujourdhui = maintenant.date()
    controle = aujourdhui + timedelta(days=1)
    pid = depot_patients.creer(conn, "Lalla Fatma (fictive)", maintenant, "g/L", {"sulfamides", "autres_comprimes"})
    mettre_a_jour_profil(conn, pid, ProfilIn(type_diabete="type2", objectif="allege",
                                             annee_naissance=maintenant.year - 78, vit_seul=True))
    plan = Plan(prises=[Prise("metformine", "Metformine 1000", ["08:00", "20:00"], "1 comprimé matin et soir, au repas"),
                        Prise("gliclazide", "Gliclazide 60", ["08:00"], "1 comprimé le matin, au petit-déjeuner")],
                controles=[controle], depuis=aujourdhui - timedelta(days=13), ramadan="non_discute", saisi_par="proche")
    depot_plans.enregistrer(conn, pid, plan, maintenant)
    moments = ((7, 20, "a_jeun", None), (12, 30, "avant_repas", "dejeuner"), (15, 0, "apres_repas", "dejeuner"),
               (19, 30, "avant_repas", "diner"), (22, 0, "apres_repas", "diner"))
    for k in (3, 2, 1):            # elle écrit sur la feuille ; son fils la photographie le soir
        j = controle - timedelta(days=k)
        for idx, (h, mi, moment, repas) in enumerate(moments):
            quand = _a(j, h, mi)
            if quand > maintenant or (k, idx) == (3, 3):
                continue
            source = "telephone" if (k, idx) in ((1, 0), (1, 1)) else "feuille"
            _mesure(conn, pid, quand, (152, 118, 188, 124, 176)[idx] + rnd.randint(-14, 14), moment, repas=repas,
                    source_heure=source, saisi_par="proche")
    _mesure(conn, pid, maintenant - timedelta(days=9, hours=2), 63, "autre", contexte=("tremblements_sueurs", "repas_saute"),
            symptomes=True, saisi_par="proche")
    _prises_declarees(conn, pid, plan, aujourdhui - timedelta(days=13), maintenant, rnd, 0.15, "aidant",
                      toutes_les_heures=True)
    depot_questions.ajouter_question(conn, pid, "Elle a souvent la tête qui tourne vers 17 h : faut-il revoir le "
                                     "comprimé du matin ?", None, "proche", maintenant - timedelta(days=2))
    depot_acces.ajouter(conn, pid, "aidant", "Karim (fils, fictif)", empreinte(CODE_PROCHE_DEMO), maintenant)
    return pid, CODE_PROCHE_DEMO


@dataclass(frozen=True)
class Demo:
    hedi: int
    am_hedi: int
    code_aidant_am_hedi: str
    sarra: int
    lalla_fatma: int
    code_proche_lalla_fatma: str
    code_medecin_am_hedi: str
    medecin_id: int


def semer_tout(conn: sqlite3.Connection, maintenant: datetime) -> Demo:
    maintenant = maintenant.replace(second=0, microsecond=0)
    hedi = semer_hedi(conn, maintenant)
    am_hedi, code_aidant = semer_am_hedi(conn, maintenant)
    sarra = semer_sarra(conn, maintenant)
    fatma, code_proche = semer_lalla_fatma(conn, maintenant)
    fin = maintenant + timedelta(days=30)
    code_med = nouveau_code()
    depot_acces.ajouter(conn, am_hedi, "medecin", "Médecin (démo)", empreinte(code_med), maintenant, expire=fin)
    for cle, pid in (("am_hedi", am_hedi), ("sarra", sarra), ("lalla_fatma", fatma)):
        tel, pin = COMPTES_PATIENTS[cle]
        depot_comptes.creer_compte_patient(conn, pid, tel, hacher(pin), maintenant)
    nom, email, mdp, specialite = COMPTE_MEDECIN
    mid = depot_comptes.creer_medecin(conn, nom, email, hacher(mdp), specialite, maintenant)
    for pid in (am_hedi, sarra, fatma):
        cid = depot_acces.ajouter(conn, pid, "medecin", nom, empreinte(nouveau_code()), maintenant, expire=fin)
        depot_comptes.lier_medecin(conn, mid, pid, cid, maintenant)
    return Demo(hedi, am_hedi, code_aidant, sarra, fatma, code_proche, code_med, mid)
