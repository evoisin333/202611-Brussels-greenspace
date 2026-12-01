-- 27_creer_base.sql — Phase 3.2 : base, rôles, extensions, schémas et droits
--
-- À lancer en superutilisateur postgres, connecté à la base « postgres », depuis la racine du dépôt
-- (Miniforge Prompt) :
--   set "PSQL=C:\Program Files\PostgreSQL\18\bin\psql.exe"
--   "%PSQL%" -U postgres -h localhost -d postgres -v ville=bruxelles -f 03_sql\27_creer_base.sql
--
-- Aucun mot de passe dans ce fichier : psql les demande à la première exécution.
-- Relançable sans risque : ce qui existe déjà n'est ni recréé ni modifié.

\set ON_ERROR_STOP on
-- Ce fichier est en UTF-8 : on le dit à psql (sinon les accents des commentaires SQL seraient mal stockés)
\encoding UTF8

-- Nom de la base à partir de la ville (même règle que PG_BASE dans config.py)
\if :{?ville}
\else
  \echo 'ERREUR : ajoute -v ville=bruxelles à la commande.'
  \quit
\endif
\set base chaleur_ :ville
\echo 'Base visée :' :base


-- 1. Le serveur n'écoute que sur ce PC (réglage du 01/12/2026, lu au redémarrage du service)
ALTER SYSTEM SET listen_addresses = 'localhost';


-- 2. Rôles, créés seulement s'ils n'existent pas
-- \gexec exécute la commande écrite par le SELECT ; si le SELECT ne renvoie rien, rien n'est exécuté
SELECT 'CREATE ROLE chaleur_proprio LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE'
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'chaleur_proprio') \gexec

SELECT 'CREATE ROLE chaleur_lecture LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE'
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'chaleur_lecture') \gexec

COMMENT ON ROLE chaleur_proprio IS 'Écrit dans la base (scripts Python et SQL du projet)';
COMMENT ON ROLE chaleur_lecture IS 'Lecture seule (ArcGIS Pro)';


-- 3. Mots de passe : demandés seulement si le rôle n'en a pas encore
-- \gset range le résultat du SELECT dans la variable psql « sans_mdp » (t = vrai, f = faux)
SELECT rolpassword IS NULL AS sans_mdp FROM pg_authid WHERE rolname = 'chaleur_proprio' \gset
\if :sans_mdp
  \echo 'Nouveau mot de passe pour chaleur_proprio (deux fois) :'
  \password chaleur_proprio
\endif

SELECT rolpassword IS NULL AS sans_mdp FROM pg_authid WHERE rolname = 'chaleur_lecture' \gset
\if :sans_mdp
  \echo 'Nouveau mot de passe pour chaleur_lecture (deux fois) :'
  \password chaleur_lecture
\endif


-- 4. Base, créée seulement si elle n'existe pas ; UTF8 pour les accents (« Forêt de Soignes »)
SELECT format('CREATE DATABASE %I OWNER chaleur_proprio ENCODING ''UTF8'' TEMPLATE template0', :'base')
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = :'base') \gexec

-- Personne d'autre que le propriétaire et chaleur_lecture ne peut s'y connecter
REVOKE CONNECT ON DATABASE :"base" FROM PUBLIC;
GRANT CONNECT ON DATABASE :"base" TO chaleur_lecture;


-- 5. On passe dans la nouvelle base (toujours en postgres : les extensions demandent un superutilisateur)
\connect :base

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pgrouting;

CREATE SCHEMA IF NOT EXISTS brut AUTHORIZATION chaleur_proprio;
CREATE SCHEMA IF NOT EXISTS ref AUTHORIZATION chaleur_proprio;
CREATE SCHEMA IF NOT EXISTS resultats AUTHORIZATION chaleur_proprio;

COMMENT ON SCHEMA brut IS 'Données telles que téléchargées';
COMMENT ON SCHEMA ref IS 'Données de référence nettoyées, en Lambert 72 (EPSG:31370)';
COMMENT ON SCHEMA resultats IS 'Résultats des calculs';


-- 6. Droits de chaleur_lecture : voir et lire, jamais écrire
GRANT USAGE ON SCHEMA brut, ref, resultats TO chaleur_lecture;
GRANT SELECT ON ALL TABLES IN SCHEMA brut, ref, resultats TO chaleur_lecture;

-- Les tables que chaleur_proprio créera plus tard seront lisibles elles aussi
-- (seulement celles créées PAR chaleur_proprio : ne jamais créer de table du projet en postgres)
ALTER DEFAULT PRIVILEGES FOR ROLE chaleur_proprio IN SCHEMA brut, ref, resultats
  GRANT SELECT ON TABLES TO chaleur_lecture;

\echo 'Terminé. Lance maintenant le contrôle 28 (00_audit\\28_controle_base.py).'
