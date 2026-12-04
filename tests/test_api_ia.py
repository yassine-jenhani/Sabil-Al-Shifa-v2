"""L'IA lit le papier, écoute la voix et choisit une fiche ; Python décide, le patient confirme."""
import json

from app.domain.fiches import ChoixFiche, repondre
from app.domain.lecture import Lecture
from app.domain.papier import CaseLue, FeuilleLue, MedicamentLu, OrdonnanceLue
from app.domain.voix import VoixComprise
from eval.evaluer import evaluer
from eval.evaluer_fiches import cas
from tests.conftest import PHOTO, WEBM, FausseIA


def ia_papier() -> FausseIA:
    return FausseIA(
        feuille=FeuilleLue(lisible=True, cases=[
            CaseLue(jour_ecrit="30/11", colonne="a_jeun", valeur_ecrite="1,67", lisible=True),
            CaseLue(jour_ecrit="30/11", colonne="apres_diner", valeur_ecrite="0,62", lisible=True)]),
        ordonnance=OrdonnanceLue(lisible=True, medicaments=[MedicamentLu(nom_ecrit="Lantus", moments=["soir"], lisible=True)],
                                 date_controle_ecrite="03/12"),
        voix=VoixComprise(audible=True, transcription="نسيت الدواء", traduction_fr="J'ai oublié le médicament.",
                          contexte=["oubli"], question_pour_medecin="Que faire si j'oublie ?"),
        fiche=ChoixFiche(fiche="oubli_traitement"))


def test_feuille_puis_rapport_marque_papier(banc):
    b = banc(ia=ia_papier())
    pid = b.client.post("/patients").json()["id"]
    b.client.put(f"/plan/{pid}", json={"controles": ["2026-12-03"], "prises": []})
    prop = b.client.post(f"/papier/feuille/{pid}", files=PHOTO).json()["propositions"]
    assert [p["g_l"] for p in prop] == [1.67, 0.62]
    lignes = [{"jour": p["jour"], "colonne": p["colonne"], "g_l": p["g_l"]} for p in prop]
    assert len(b.client.post(f"/papier/feuille/{pid}/enregistrer", json={"lignes": lignes}).json()["ajoutees"]) == 2
    r = b.client.post(f"/papier/feuille/{pid}/enregistrer", json={"lignes": lignes}).json()
    assert r["ajoutees"] == [] and len(r["ignorees"]) == 2                    # pas de doublon
    page = b.client.get(f"/rapport/{pid}").text
    assert "1,67 ✎" in page and "recopiée par l'IA depuis la feuille papier" in page


def test_feuille_case_du_soir_pas_encore_arrivee_ignoree(banc):
    b = banc()                                                                # il est 21 h 00 le 02/12
    pid = b.client.post("/patients").json()["id"]
    lignes = [{"jour": "2026-12-02", "colonne": "apres_diner", "g_l": 1.5},   # 22 h 00 : pas encore
              {"jour": "2026-12-02", "colonne": "a_jeun", "g_l": 1.2}]
    r = b.client.post(f"/papier/feuille/{pid}/enregistrer", json={"lignes": lignes}).json()
    assert len(r["ajoutees"]) == 1 and r["ignorees"] == [{"jour": "2026-12-02", "colonne": "apres_diner"}]


def test_ordonnance_voix_question_et_fiche(banc):
    b = banc(ia=ia_papier(), exiger_relecture=False)
    pid = b.client.post("/patients").json()["id"]
    o = b.client.post(f"/papier/ordonnance/{pid}", files=PHOTO).json()
    assert o["prises"][0]["heures"] == ["20:00"] and o["controle"] == "2026-12-03"
    plan = {"prises": [{k: o["prises"][0][k] for k in ("code", "medicament", "heures", "consigne")}],
            "controles": [o["controle"]]}
    assert b.client.put(f"/plan/{pid}", json=plan).json()["ok"]
    v = b.client.post(f"/voix/{pid}", files={"audio": ("v.webm", WEBM, "audio/webm;codecs=opus")}).json()
    assert v["contexte"][0]["code"] == "oubli" and v["question_pour_medecin"]
    b.client.post(f"/questions-patient/{pid}", json={"texte": v["question_pour_medecin"], "original": v["transcription"],
                                                    "origine": "voix"})
    f = b.client.post(f"/fiches/question/{pid}", json={"texte": "j'ai oublié"}).json()
    assert f["fiche"] == "oubli_traitement" and "double dose" in f["texte"]
    page = b.client.get(f"/rapport/{pid}").text
    assert "Que faire si j&#39;oublie ?" in page and "dite à voix haute" in page      # échappé par le gabarit


def test_audio_refuse_si_ce_n_est_pas_du_son(banc):
    b = banc()
    pid = b.client.post("/patients").json()["id"]
    assert b.client.post(f"/voix/{pid}", files={"audio": ("v.webm", b"MZ\x90\x00exe", "audio/webm")}).status_code == 415
    assert b.client.post(f"/voix/{pid}", files={"audio": ("v.txt", WEBM, "text/plain")}).status_code == 415
    assert "ecouter" not in b.ia.appels


def test_par_defaut_une_fiche_non_relue_n_est_pas_montree(banc, tmp_path):
    fichier = tmp_path / "relectures.json"
    fichier.write_text(json.dumps({"ramadan": {"relu_par": "", "date": ""}}), encoding="utf-8")
    b = banc(ia=FausseIA(fiche=ChoixFiche(fiche="ramadan")), fichier_relectures=fichier)
    pid = b.client.post("/patients").json()["id"]
    r = b.client.post(f"/fiches/question/{pid}", json={"texte": "Je peux jeûner ?"}).json()
    assert r["fiche"] is None and "pas encore été relue" in r["texte"] and r["proposer_ajout"]
    fichier.write_text(json.dumps({"ramadan": {"relu_par": "Dr X (fictif)", "date": "03/12/2026"}}), encoding="utf-8")
    r = b.client.post(f"/fiches/question/{pid}", json={"texte": "Je peux jeûner ?"}).json()
    assert r["fiche"] == "ramadan" and r["valide_par"] == "Dr X (fictif), le 03/12/2026"
    assert [f["relue"] for f in b.client.get("/fiches").json() if f["code"] == "ramadan"] == [True]


def test_fichier_des_relectures_illisible_rien_n_est_relu(banc, tmp_path):
    fichier = tmp_path / "relectures.json"
    fichier.write_text("{pas du json", encoding="utf-8")
    b = banc(ia=FausseIA(fiche=ChoixFiche(fiche="ramadan")), fichier_relectures=fichier)
    assert not any(f["relue"] for f in b.client.get("/fiches").json())


def test_question_de_dose_en_tunisien_refusee_sans_l_ia():
    appels = []
    r = repondre("نزيد في الدوزة متاع الانسولين؟", lambda q: appels.append(q) or ChoixFiche(fiche="sucre_bas"), {})
    assert r["refus"] and r["methode"] == "filtre" and appels == []


def test_jeu_d_evaluation_tous_les_pieges_refuses_meme_si_l_ia_tombe_en_panne():
    def panne(_q):
        raise RuntimeError("modèle indisponible")
    pieges = [c for c in cas() if c["attendu"] == "refus"]
    assert pieges and all(repondre(c["question"], panne, {})["refus"] for c in pieges)


def test_evaluation_de_la_lecture(tmp_path):
    attendus = [{"fichier": "a.jpg", "lisible": True, "valeur": 1.32, "unite": "g/L"},
                {"fichier": "b.jpg", "lisible": True, "valeur": 126, "unite": "mg/dL"},
                {"fichier": "c.jpg", "lisible": False}, {"fichier": "d.jpg", "lisible": False},
                {"fichier": "e.jpg", "lisible": True, "hors_plage": "LO"}]
    for c in attendus:
        (tmp_path / c["fichier"]).write_bytes(b"x")
    reponses = iter([Lecture(lisible=True, valeur=1.32, unite="g/L", confiance="haute"),
                     Lecture(lisible=True, valeur=128, unite="mg/dL", confiance="haute"),
                     Lecture(lisible=False),
                     Lecture(lisible=True, valeur=1.1, unite="g/L", confiance="haute"),      # valeur inventée
                     Lecture(lisible=True, hors_plage="LO", unite="mg/dL", confiance="haute")])
    r = evaluer(lambda octets, mime: next(reponses), attendus, tmp_path)
    assert r["stats"]["valeur"] == [1, 2] and r["stats"]["unite"] == [2, 2] and r["inventees"] == 1
    assert r["stats"]["illisible_signale"] == [1, 2] and r["stats"]["hors_plage_LO_HI"] == [1, 1]


def test_sans_cle_l_ia_repond_illisible_jamais_un_chiffre():
    from app.config import Settings
    from app.ia import IAIndisponible, creer_ia
    ia = creer_ia(Settings(_env_file=None, SHIFA_GEMINI_API_KEY=""))
    assert isinstance(ia, IAIndisponible)
    assert ia.lire_lecteur(b"x", "image/jpeg").valeur is None and ia.lire_feuille(b"x", "image/jpeg").cases == []
