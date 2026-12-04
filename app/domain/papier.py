"""Lire le papier du médecin : schémas imposés au modèle et règles Python (aucun appel réseau ici).
- La feuille d'ordonnance où le médecin a dessiné le tableau des 3 jours, remplie à la main par le patient.
- L'ordonnance elle-même (noms des médicaments, moments de prise, date du prochain contrôle).
L'IA RECOPIE ce qui est écrit dans un schéma imposé ; Python convertit, vérifie et propose ; le patient (ou l'aidant)
confirme chaque ligne. Un nom de médicament inconnu n'est jamais deviné ; une dose écrite est seulement recopiée,
jamais utilisée pour un calcul."""
import re
import unicodedata
from collections.abc import Iterable
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from app.domain.formats import mg_vers_g_l
from app.domain.medicaments import CLASSES, classer
from app.domain.plan import COLONNES, LIBELLES, Plan, colonne_de, heures_cycle
from app.domain.regles import vers_mg_dl

Colonne = Literal["a_jeun", "avant_dejeuner", "apres_dejeuner", "avant_diner", "apres_diner", "inconnue"]


# ---------- Schémas imposés au modèle ----------
class CaseLue(BaseModel):
    jour_ecrit: str = Field(description="Date de la ligne, recopiée telle qu'écrite (ex. '30/11'). Chaîne vide si absente.")
    colonne: Colonne = Field(description="Moment de la colonne d'après son en-tête : à jeun, avant ou après le déjeuner, "
                                         "avant ou après le dîner. 'inconnue' si l'en-tête ne permet pas de le savoir.")
    valeur_ecrite: str = Field(description="Valeur écrite à la main, recopiée telle quelle (ex. '1,32'). Vide si la case est vide.")
    lisible: bool = Field(description="false si tu n'es pas certain de chaque chiffre de cette case.")


class FeuilleLue(BaseModel):
    lisible: bool = Field(description="false si la photo ne montre pas un tableau de glycémies lisible.")
    unite_ecrite: Literal["g/L", "mg/dL", "mmol/L"] | None = Field(None, description="Unité écrite sur la feuille, sinon null.")
    cases: list[CaseLue] = Field(default_factory=list, description="Une entrée par case remplie du tableau.")
    probleme: str | None = None


class MedicamentLu(BaseModel):
    nom_ecrit: str = Field(description="Nom du médicament recopié tel qu'écrit. Ne jamais corriger ni deviner.")
    moments: list[Literal["matin", "midi", "soir", "coucher"]] = Field(default_factory=list,
                                                                       description="Moments de prise écrits, seulement s'ils le sont.")
    heures_ecrites: list[str] = Field(default_factory=list, description="Heures écrites (ex. '8h', '20h30'), seulement si elles le sont.")
    consigne_ecrite: str = Field("", description="Le reste de la ligne recopié tel quel (dose, durée...). Ne rien ajouter.")
    lisible: bool = Field(description="false si tu n'es pas certain du nom.")


class OrdonnanceLue(BaseModel):
    lisible: bool
    medicaments: list[MedicamentLu] = Field(default_factory=list)
    date_controle_ecrite: str | None = Field(None, description="Date du prochain contrôle si elle est écrite, recopiée telle quelle.")
    probleme: str | None = None


_DATE_ECRITE = re.compile(r"(\d{1,2})\s*[/.\-]\s*(\d{1,2})(?:\s*[/.\-]\s*(\d{2,4}))?")


def _lire_date(texte: str | None) -> tuple[int, int, int | None] | None:
    """'30/11' -> (30, 11, None) ; '30/11/25' -> (30, 11, 2025). None si aucune date n'est reconnue."""
    m = _DATE_ECRITE.search(texte or "")
    if not m:
        return None
    annee = int(m.group(3)) if m.group(3) else None
    if annee is not None and annee < 100:
        annee += 2000
    return int(m.group(1)), int(m.group(2)), annee


def date_passee(texte: str | None, aujourdhui: date) -> date | None:
    """'30/11' -> la date passée (ou du jour) la plus proche ; None si illisible."""
    lu = _lire_date(texte)
    if lu is None:
        return None
    jour, mois, annee = lu
    try:
        if annee is not None:
            d = date(annee, mois, jour)
            return d if d <= aujourdhui else None
        d = date(aujourdhui.year, mois, jour)
        return d if d <= aujourdhui else date(aujourdhui.year - 1, mois, jour)
    except ValueError:
        return None


def date_future(texte: str | None, aujourdhui: date) -> date | None:
    """Date du prochain contrôle : la date à venir (ou du jour) la plus proche ; None si illisible."""
    lu = _lire_date(texte)
    if lu is None:
        return None
    jour, mois, annee = lu
    try:
        if annee is not None:
            d = date(annee, mois, jour)
            return d if d >= aujourdhui else None
        d = date(aujourdhui.year, mois, jour)
        return d if d >= aujourdhui else date(aujourdhui.year + 1, mois, jour)
    except ValueError:
        return None

def valeur(texte: str) -> float | None:
    t = (texte or "").strip().replace(",", ".").replace(" ", "")
    return float(t) if re.fullmatch(r"\d{1,3}(\.\d{1,2})?", t) else None


def interpreter_feuille(f: FeuilleLue, unite_profil: str | None, aujourdhui: date,
                        mesures_existantes: Iterable[dict] = ()) -> dict:
    """Propositions à confirmer, une par case. Rien n'est enregistré ici."""
    deja = {(m["date"].date(), colonne_de(m)) for m in mesures_existantes}
    out = []
    if not f.lisible:
        return {"lisible": False, "probleme": f.probleme or "Feuille illisible.", "propositions": []}
    unite, supposee = f.unite_ecrite or unite_profil, False
    if unite is None:                                       # ni écrite ni connue : déduite de l'ordre de grandeur
        vals = [v for v in (valeur(c.valeur_ecrite) for c in f.cases) if v is not None]
        unite = "mg/dL" if vals and max(vals) > 30 else ("g/L" if vals and max(vals) <= 4 else None)
        supposee = unite is not None
    for c in f.cases:
        if not c.valeur_ecrite.strip():
            continue
        raisons = []
        d = date_passee(c.jour_ecrit, aujourdhui)
        if d is None:
            raisons.append("date illisible")
        v = valeur(c.valeur_ecrite)
        mg, douteux = (vers_mg_dl(v, unite, None) if v is not None else (None, True))
        if v is None or douteux:
            raisons.append("valeur à vérifier")
        if not c.lisible:
            raisons.append("écriture peu lisible")
        if c.colonne == "inconnue":
            raisons.append("moment inconnu")
        doublon = d is not None and (d, c.colonne) in deja
        out.append({"jour": d.isoformat() if d else None, "jour_ecrit": c.jour_ecrit, "colonne": c.colonne,
                    "libelle": LIBELLES.get(c.colonne, "Moment inconnu"), "valeur_ecrite": c.valeur_ecrite,
                    "mg": mg, "g_l": mg_vers_g_l(mg) if mg else None, "a_confirmer": bool(raisons),
                    "raisons": raisons, "deja_dans_le_carnet": doublon,
                    "coche": not raisons and not doublon})
    return {"lisible": True, "unite": unite, "unite_supposee": supposee, "propositions": out,
            "note": ("Unité non écrite : " + unite + " d'après l'ordre de grandeur des valeurs. Vérifiez." if supposee else None)}


def _heure(texte: str) -> str | None:
    m = re.fullmatch(r"\s*(\d{1,2})\s*(?:h|:|H)\s*(\d{2})?\s*", texte or "")
    if not m or int(m.group(1)) > 23:
        return None
    return f"{int(m.group(1)):02d}:{int(m.group(2) or 0):02d}"


def _code(nom: str, pris: set[str]) -> str:
    base = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode().lower()
    base = re.sub(r"[^a-z0-9]+", "_", base).strip("_")[:24] or "medicament"
    code, k = base, 2
    while code in pris:
        code, k = f"{base[:21]}_{k}", k + 1
    pris.add(code)
    return code


def interpreter_ordonnance(o: OrdonnanceLue, plan: Plan | None, aujourdhui: date) -> dict:
    """Propose des prises pour « le plan de mon médecin ». Le patient confirme ; la consigne reste telle qu'écrite."""
    if not o.lisible:
        return {"lisible": False, "probleme": o.probleme or "Ordonnance illisible.", "prises": [], "controle": None}
    plan = plan or Plan()
    defaut = {"matin": "08:00", "midi": plan.dejeuner, "soir": plan.diner, "coucher": "22:00"}
    pris, prises = {p.code for p in plan.prises}, []
    for m in o.medicaments:
        heures = sorted({h for h in (_heure(x) for x in m.heures_ecrites) if h} | {defaut[x] for x in m.moments})
        classe = classer(m.nom_ecrit)
        a_verifier = []
        if classe is None:
            a_verifier.append("nom non reconnu : à vérifier avec le pharmacien")
        if not m.lisible:
            a_verifier.append("écriture peu lisible")
        if not heures:
            a_verifier.append("heure de prise non écrite : à choisir")
        prises.append({"code": _code(m.nom_ecrit, pris), "medicament": m.nom_ecrit.strip()[:60], "heures": heures,
                       "consigne": m.consigne_ecrite.strip()[:200], "verifie_par_medecin": False,
                       "classe": CLASSES[classe][0] if classe else None, "a_verifier": a_verifier})
    ctrl = date_future(o.date_controle_ecrite, aujourdhui) if o.date_controle_ecrite else None
    return {"lisible": True, "prises": prises, "controle": ctrl.isoformat() if ctrl else None,
            "avertissement": "Vérifiez chaque ligne avec l'ordonnance sous les yeux. Shifa AI recopie la consigne "
                             "sans la modifier ni calculer de dose."}


def heures_par_colonne(plan: Plan | None) -> dict[str, str]:
    return heures_cycle(plan or Plan())


COLONNES_VALIDES = set(COLONNES)