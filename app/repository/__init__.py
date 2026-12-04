from app.repository.connexion import connexion
from app.repository.mesures import ajouter_mesure, mesures_de
from app.repository.patients import (creer_patient, mettre_a_jour_profil, noter_suivi,
                                     prenom_de, profil_de, suivi_de, unite_de)
from app.repository.plans import enregistrer_plan, noter_prise, plan_de, prises_de
from app.repository.aidants import (aidant_par_empreinte, aidants_de, ajouter_aidant, noter_reponses,
                                    reponses_de, revoquer_aidant)
from app.repository.questions import ajouter_question, questions_de