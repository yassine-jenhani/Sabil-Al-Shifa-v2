from datetime import date, datetime, timedelta

from app.domain.plan import Plan, Prise

NOW = datetime(2026, 12, 1, 20, 0)
CONTROLE = date(2026, 12, 10)
PRECEDENT = date(2026, 9, 10)


def mk(i, jours_avant, h, mg, moment, **kw):
    d = (NOW - timedelta(days=jours_avant)).replace(hour=h, minute=0)
    return {"id": f"m{i}", "date": d, "mg": mg, "moment": moment, **kw}


def patient_hedi():
    """Fictif. Insuline lente + metformine. Réveils élevés, 2 hypos dont une la nuit, un repas sauté."""
    L, i = [], 0
    for j in range(1, 11):                       # 10 jours : réveil haut, soir correct
        i += 1
        L.append(mk(i, j, 7, 150 + 5 * (j % 4), "a_jeun"))
        i += 1
        L.append(mk(i, j, 20, 190 if j % 2 else 120, "apres_repas"))
    i += 1
    L.append(mk(i, 3, 3, 52, "nuit", symptomes=True))
    i += 1
    L.append(mk(i, 5, 15, 66, "avant_repas", contexte={"repas_saute"}))
    return L


def plan_demo(**kw):
    base_kw = {
        "prises": [Prise("insuline_soir", "Insuline lente", ["21:00"], "comme écrit sur l'ordonnance"),
                   Prise("comprime_matin", "Metformine", ["08:00"])],
        "controles": [PRECEDENT, CONTROLE],
        "depuis": date(2026, 9, 1),
    }
    base_kw.update(kw)
    return Plan(**base_kw)


def mesure(i, dt, mg, moment, repas=None, contexte=(), symptomes=False):
    return {"id": f"m{i}", "date": dt, "mg": mg, "moment": moment, "repas": repas, "contexte": set(contexte),
            "corrige": False, "symptomes": symptomes}


def cycle_complet(controle, mg=150, debut=0):
    out, i = [], debut
    for j in (controle - timedelta(days=k) for k in (3, 2, 1)):
        for h, moment, repas in ((7, "a_jeun", None), (12, "avant_repas", "dejeuner"), (15, "apres_repas", "dejeuner"),
                                 (19, "avant_repas", "diner"), (22, "apres_repas", "diner")):
            i += 1
            out.append(mesure(i, datetime.combine(j, datetime.min.time()).replace(hour=h), mg, moment, repas))
    return out
