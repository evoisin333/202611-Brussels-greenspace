# 28_controle_base.py — Contrôle 3.2 (lecture seule) : base, rôles, extensions, schémas, droits, ST_Transform
#
# Lancer depuis la racine du dépôt (Miniforge Prompt, environnement chaleur) :
#   python 00_audit\28_controle_base.py
# Se connecte en postgres (mot de passe demandé, jamais enregistré), en session lecture seule.

import sys
from getpass import getpass
from pathlib import Path

import psycopg2
from pyproj import Transformer

# Rend config.py (à la racine du dépôt) importable
RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))
import config  # noqa: E402

# --- Critères fixés avant l'exécution ---
SCHEMAS = ["brut", "ref", "resultats"]
POSTGIS_ATTENDU = "3.6.2"
PGROUTING_ATTENDU = "4."               # version majeure
POINT_TEST_WGS84 = (4.3524, 50.8467)   # Grand-Place (lon, lat), point de test
EMPRISE_L72 = (140000, 160000, 160000, 180000)  # x_min, x_max, y_min, y_max : centre de Bruxelles, large
ECART_MAX_M = 1.0                      # PostGIS et pyproj peuvent choisir une transformation de datum différente (~1 m, audit 13)

PROPRIO = config.PG_ROLE_PROPRIO
LECTURE = config.PG_ROLE_LECTURE
bilan = {"PASS": 0, "FAIL": 0}


def verifie(condition, message):
    statut = "PASS" if condition else "FAIL"
    bilan[statut] += 1
    print(f"{statut}  {message}")


def info(message):
    print(f"INFO  {message}")


def valeur(sql, params=None):
    """Exécute une requête et renvoie la première valeur de la première ligne (None si aucune ligne)."""
    cur.execute(sql, params)
    ligne = cur.fetchone()
    return ligne[0] if ligne else None


# --- Connexion ---
print(f"\nConnexion à {config.PG_BASE} ({config.PG_HOTE}:{config.PG_PORT}) en postgres, lecture seule")
try:
    conn = psycopg2.connect(host=config.PG_HOTE, port=config.PG_PORT, dbname=config.PG_BASE,
                            user="postgres", password=getpass("Mot de passe de postgres : "))
except psycopg2.OperationalError as erreur:
    print(f"FAIL  connexion impossible : {erreur}")
    sys.exit(1)
conn.set_session(readonly=True, autocommit=True)  # aucune écriture possible pendant le contrôle
cur = conn.cursor()

print("\n--- Serveur et base ---")
verifie(valeur("SHOW listen_addresses") == "localhost", "le serveur n'écoute que localhost")
encodage = valeur("SELECT pg_encoding_to_char(encoding) FROM pg_database WHERE datname = current_database()")
verifie(encodage == "UTF8", f"encodage de la base : {encodage} (attendu UTF8)")
proprio_base = valeur("SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname = current_database()")
verifie(proprio_base == PROPRIO, f"propriétaire de la base : {proprio_base} (attendu {PROPRIO})")
verifie(not valeur("SELECT has_database_privilege('public', current_database(), 'CONNECT')"),
        "PUBLIC ne peut pas se connecter à la base")
verifie(valeur("SELECT has_database_privilege(%s, current_database(), 'CONNECT')", (LECTURE,)),
        f"{LECTURE} peut se connecter à la base")

print("\n--- Rôles ---")
for role in (PROPRIO, LECTURE):
    cur.execute("SELECT rolcanlogin, rolsuper, rolcreatedb, rolcreaterole, rolpassword IS NOT NULL "
                "FROM pg_authid WHERE rolname = %s", (role,))
    ligne = cur.fetchone()
    verifie(ligne is not None, f"rôle {role} existe")
    if ligne:
        login, superu, cree_base, cree_role, a_mdp = ligne
        verifie(login, f"{role} peut se connecter (LOGIN)")
        verifie(not (superu or cree_base or cree_role), f"{role} sans droits d'administration")
        verifie(a_mdp, f"{role} a un mot de passe")

print("\n--- Extensions ---")
cur.execute("SELECT extname, extversion FROM pg_extension")
extensions = dict(cur.fetchall())
verifie(extensions.get("postgis") == POSTGIS_ATTENDU,
        f"postgis {extensions.get('postgis')} (attendu {POSTGIS_ATTENDU})")
verifie(str(extensions.get("pgrouting", "")).startswith(PGROUTING_ATTENDU),
        f"pgrouting {extensions.get('pgrouting')} (attendu {PGROUTING_ATTENDU}x)")
if "postgis" in extensions:
    info(valeur("SELECT postgis_full_version()"))

print("\n--- Schémas et droits ---")
for schema in SCHEMAS:
    proprio_schema = valeur("SELECT pg_get_userbyid(nspowner) FROM pg_namespace WHERE nspname = %s", (schema,))
    verifie(proprio_schema == PROPRIO, f"schéma {schema} : propriétaire {proprio_schema} (attendu {PROPRIO})")
    if proprio_schema is None:
        continue  # schéma absent : les tests de droits n'ont pas de sens
    verifie(valeur("SELECT has_schema_privilege(%s, %s, 'USAGE')", (LECTURE, schema)),
            f"{LECTURE} voit le schéma {schema}")
    verifie(not valeur("SELECT has_schema_privilege(%s, %s, 'CREATE')", (LECTURE, schema)),
            f"{LECTURE} ne peut rien créer dans {schema}")
verifie(not valeur("SELECT has_schema_privilege(%s, 'public', 'CREATE')", (LECTURE,)),
        f"{LECTURE} ne peut rien créer dans public")

# Droits par défaut : futures tables créées par PROPRIO lisibles par LECTURE ('r' = SELECT)
cur.execute("""
    SELECT n.nspname, d.defaclacl::text
    FROM pg_default_acl d
    JOIN pg_namespace n ON n.oid = d.defaclnamespace
    WHERE d.defaclrole = %s::regrole AND d.defaclobjtype = 'r'
""", (PROPRIO,))
droits_defaut = dict(cur.fetchall())
for schema in SCHEMAS:
    verifie(f"{LECTURE}=r/{PROPRIO}" in droits_defaut.get(schema, ""),
            f"futures tables de {schema} lisibles par {LECTURE}, et seulement lisibles")

print("\n--- ST_Transform (données PROJ trouvées par PostGIS ?) ---")
lon, lat = POINT_TEST_WGS84
try:
    cur.execute("SELECT ST_X(g), ST_Y(g) FROM "
                "(SELECT ST_Transform(ST_SetSRID(ST_MakePoint(%s, %s), 4326), 31370) AS g) AS t", (lon, lat))
    x_pg, y_pg = cur.fetchone()
except psycopg2.Error as erreur:
    verifie(False, f"ST_Transform a échoué : {erreur}")
else:
    x_py, y_py = Transformer.from_crs(4326, 31370, always_xy=True).transform(lon, lat)
    ecart = ((x_pg - x_py) ** 2 + (y_pg - y_py) ** 2) ** 0.5
    info(f"PostGIS : X = {x_pg:.2f}, Y = {y_pg:.2f} | pyproj : X = {x_py:.2f}, Y = {y_py:.2f}")
    x_min, x_max, y_min, y_max = EMPRISE_L72
    verifie(x_min < x_pg < x_max and y_min < y_pg < y_max, "point transformé au centre de Bruxelles (Lambert 72)")
    verifie(ecart <= ECART_MAX_M, f"PostGIS et pyproj d'accord : écart {ecart:.3f} m (max {ECART_MAX_M} m)")

conn.close()
print(f"\nBilan : {bilan['PASS']} PASS, {bilan['FAIL']} FAIL")
