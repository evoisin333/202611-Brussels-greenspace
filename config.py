# config.py — paramètres du projet
# C'est le SEUL fichier à modifier pour changer de ville ou de période.
# Tous les scripts lisent leurs paramètres ici.

from pathlib import Path

# Dossier racine du dépôt (le dossier qui contient ce fichier)
RACINE = Path(__file__).resolve().parent

# --- Ville étudiée ---
VILLE = "bruxelles"

# Emprise de recherche en WGS84 : (lon_min, lat_min, lon_max, lat_max)
# Volontairement plus large que la Région (marge de quelques km) :
# la limite exacte viendra de la couche régionale (audit, étape 1.7).
EMPRISE_WGS84 = (4.20, 50.74, 4.52, 50.94)
CRS_CALCUL = "EPSG:31370"   # Lambert 72 : CRS de calcul des vecteurs (phase 2, étape 2.1)

# --- Période ---
ANNEES = list(range(2020, 2026))        # analyse : 2020 à 2025 inclus
ANNEES_AUDIT = list(range(2013, 2026))  # audit Landsat : 2013 à 2025 (repli possible)
MOIS_ETE = [6, 7, 8]                    # juin, juillet, août

# --- Dossiers (chemins relatifs à la racine du dépôt) ---
DATA_BRUT = RACINE / "data" / "brut" / VILLE        # téléchargements, jamais modifiés
DATA_TRAVAIL = RACINE / "data" / "travail" / VILLE  # extractions légères, fichiers intermédiaires
AUDIT = RACINE / "data" / "travail" / VILLE / "audit"
RESULTATS = RACINE / "05_resultats"                 # CSV qui font foi
FIGURES = RACINE / "06_figures"

# --- Espaces verts accessibles : filtre principal (phase 2, étape 2.2) ---
# Définition « zones de carence » de Bruxelles Environnement : accessible de droit,
# plus de 50 % de couverture végétale, aménagé pour le public.
EV_STATUT = ["Public", "Public/privé"]  # « espace à caractère public » (Plan Nature 2016), pas la propriété du sol
EV_PCT_VEG_MIN = 50                     # couverture strictement supérieure (« plus de 50 % »)
EV_EAU_COMPTEE = True                   # couverture = pct_veg + pct_water (IBSA, Focus n° 63)
EV_SOUS_TYPES = ["Bois et forêt", "Espace vert aménagé", "Cimetière", "Abords de voirie"]

# --- Réseau piéton (phase 2, étape 2.3) ---
SEUIL_ENTREE_DIFFUSE_M = 10   # entrée diffuse : voie à moins de 10 m d'un espace vert sans entrée ponctuelle
ENTREE_PENETRATION_M = 5      # entrée ponctuelle : la voie atteint l'intérieur de l'espace rétréci de 5 m
EV_FERMES_PGS_ID = ["11006"]   # bois du CERIA (Anderlecht) : fermé, vérifié sur Street View le 24/11/2026

# --- Population (phase 2, étape 2.4) ---
SEUIL_POP_SECTEUR = 50        # secteurs de moins de 50 hab. exclus des statistiques (gardés dans les totaux)

# --- Indicateur d'accès (phase 2, étape 2.5) : fixé le 26/11/2026, avant tout calcul de distance ---
SEUIL_GRAND_EV_HA = 1         # espace « grand » si surface >= 1 ha (sinon « petit »)
DIST_PETIT_EV_M = 200         # accès si un petit espace est à <= 200 m à pied (entrée la plus proche)
DIST_GRAND_EV_M = 400         # accès si un grand espace est à <= 400 m à pied
ACCROCHE_COMPTEE = True       # la distance porte -> voie la plus proche est ajoutée au trajet (pas de plafond)
VALIDATION_BE = {"carence": 0.22, "sans_grand_400m": 0.42}   # Bruxelles Environnement, données 2023
TOLERANCE_VALIDATION = 0.05   # ± 5 points : validé ; 5-10 : écart à expliquer ; > 10 : bloquant

# --- Chaleur (phase 2, étape 2.6) : fixé le 26/11/2026, avant toute lecture de température ---
SEUIL_PASSAGE_CLAIR = 0.90    # passages retenus : >= 90 % de la Région claire (pct_claire_T1, audit 04) -> 24
LST_REFERENCE = "mediane"     # LST relative = LST du pixel - médiane régionale des pixels clairs hors eau, par passage
MIN_PIXELS_SECTEUR = 20       # pixels clairs (centre dans le secteur, hors eau) requis par passage
MIN_PASSAGES_SECTEUR = 12     # passages valides requis (sur 24) ; sinon LST manquante
VARIANTE_CDIST_KM = 1.0       # variante README : pixels à moins de 1 km d'un nuage exclus
VARIANTE_STQA_K = 4.0         # variante README : pixels d'incertitude > 4 K exclus

# --- Statistiques (phase 2, étape 2.7) : fixé le 26/11/2026, avant tout résultat ---
TESTS = {                                   # liste fermée, secteurs >= 50 hab. avec LST valide
    "T1": ("lst_rel", "ndvi"),
    "T2": ("lst_rel", "part_carence"),
    "T3": ("ndvi", "part_carence"),
}
CORRELATION = "spearman"                    # sur les rangs
TEST_SIGNIFICATIVITE = "t_modifie"          # Clifford, Richardson & Hémon 1989 ; Dutilleul 1993 (taille effective)
ALPHA = 0.05                                # correction de Holm sur les 3 tests
MORAN_PERMUTATIONS = 999                    # indice de Moran : diagnostic seulement (voisins par contiguïté)
TERCILES_LST_PONDERES = True                # terciles de LST relative pondérés par la population
SEUILS_CARENCE = (1 / 3, 2 / 3)             # accès bon < 1/3 <= intermédiaire < 2/3 <= faible
SEUIL_ROBUSTESSE_DOUBLE_PEINE = 0.70        # part des habitants en double peine conservée par une variante
SEUIL_SPEARMAN_VARIANTES_LST = 0.90         # stabilité de la LST des secteurs entre variantes

# --- Base PostgreSQL (phase 3) : pas de mot de passe ici (pgpass.conf, hors dépôt) ---
PG_HOTE = "localhost"
PG_PORT = 5432
PG_BASE = f"chaleur_{VILLE}"
PG_ROLE_PROPRIO = "chaleur_proprio"
PG_ROLE_LECTURE = "chaleur_lecture"