"""API web du Catalogue de formations : fil rouge des TP Docker et Kubernetes."""
import json
import logging
import os
import socket
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, g, jsonify, request

from catalogue import FORMATIONS, prix_total, trouver

app = Flask(__name__)
app.json.ensure_ascii = False   # accents lisibles dans les réponses JSON
app.json.sort_keys = False      # les champs dans l'ordre du code
VERSION = os.getenv("APP_VERSION", "dev")
POD = socket.gethostname()  # nom du conteneur, ou du pod dans Kubernetes
FICHIER_PANNE = Path(os.getenv("FICHIER_PANNE", "/tmp/catalogue-panne"))
DOSSIER_CONFIG = Path(os.getenv("CONFIG_DIR", "/etc/catalogue"))

_verrou = threading.Lock()
_visites_locales = 0  # compteur en mémoire du processus : perdu au redémarrage

# Journaux structurés : une ligne JSON par requête, sur la sortie standard
journal = logging.getLogger("catalogue")
journal.setLevel(logging.INFO)
journal.addHandler(logging.StreamHandler())


def message_accueil():
    return os.getenv("MESSAGE_ACCUEIL", "Bienvenue sur le Catalogue")


def parametres_base():
    """Paramètres PostgreSQL si DB_HOST est défini, sinon None (mode mémoire)."""
    if not os.getenv("DB_HOST"):
        return None
    return {
        "host": os.environ["DB_HOST"],
        "port": int(os.getenv("DB_PORT", "5432")),
        "dbname": os.getenv("DB_NAME", "catalogue"),
        "user": os.getenv("DB_USER", "catalogue"),
        "password": os.getenv("DB_PASSWORD", ""),
        "connect_timeout": 3,
    }


def client_cache():
    """Client Redis si REDIS_HOST est défini, sinon None."""
    if not os.getenv("REDIS_HOST"):
        return None
    import redis
    return redis.Redis(host=os.environ["REDIS_HOST"], port=int(os.getenv("REDIS_PORT", "6379")),
                       socket_timeout=2, socket_connect_timeout=2, decode_responses=True)


def lire_formations():
    """Formations depuis PostgreSQL si configuré, sinon depuis la mémoire de l'application."""
    params = parametres_base()
    if params is None:
        return FORMATIONS, "memoire"
    import psycopg
    from psycopg.rows import dict_row
    with psycopg.connect(**params, row_factory=dict_row) as cnx:
        lignes = cnx.execute("SELECT code, titre, prix, duree_jours FROM formation ORDER BY code").fetchall()
    return [{**ligne, "prix": float(ligne["prix"])} for ligne in lignes], "postgresql"


@app.before_request
def debut():
    g.debut = time.perf_counter()


@app.after_request
def journaliser(reponse):
    sonde = request.path in ("/health", "/ready")
    if not sonde or os.getenv("JOURNAL_SONDES") == "1":
        journal.info(json.dumps({
            "@timestamp": datetime.now(timezone.utc).isoformat(),
            "niveau": "ERROR" if reponse.status_code >= 500 else "INFO",
            "service": "catalogue",
            "version": VERSION,
            "pod": POD,
            "methode": request.method,
            "route": request.path,
            "statut": reponse.status_code,
            "duree_ms": round((time.perf_counter() - g.debut) * 1000, 1),
        }, ensure_ascii=False))
    return reponse


@app.get("/")
def accueil():
    return jsonify(application="catalogue", version=VERSION, pod=POD, message=message_accueil())


@app.get("/health")
def sante():
    """Sonde de vivacité : le processus fonctionne-t-il ?"""
    if FICHIER_PANNE.exists():
        return jsonify(status="panne"), 500
    return jsonify(status="ok")


@app.get("/ready")
def pret():
    """Sonde de disponibilité : l'application peut-elle servir des requêtes ?"""
    etat = {"pret": True, "base": "non configurée", "cache": "non configuré"}
    params = parametres_base()
    if params is not None:
        try:
            import psycopg
            with psycopg.connect(**params) as cnx:
                cnx.execute("SELECT 1")
            etat["base"] = "ok"
        except Exception:
            etat["base"], etat["pret"] = "indisponible", False
    cache = client_cache()
    if cache is not None:
        try:
            cache.ping()
            etat["cache"] = "ok"
        except Exception:
            etat["cache"] = "indisponible"  # le cache est facultatif : il ne bloque pas le trafic
    return jsonify(etat), (200 if etat["pret"] else 503)


@app.get("/formations")
def formations():
    cache = client_cache()
    statut_cache = "non configuré"
    if cache is not None:
        try:
            en_cache = cache.get("formations")
            if en_cache:
                donnees = json.loads(en_cache)
                return jsonify(cache="HIT", pod=POD, **donnees)
            statut_cache = "MISS"
        except Exception:
            statut_cache = "indisponible"
    liste, source = lire_formations()
    if statut_cache == "MISS":
        try:
            cache.setex("formations", 30, json.dumps({"source": source, "formations": liste}))
        except Exception:
            statut_cache = "indisponible"
    return jsonify(cache=statut_cache, pod=POD, source=source, formations=liste)


@app.get("/formations/<code>")
def formation(code):
    f = trouver(code, lire_formations()[0])
    if f is None:
        return jsonify(erreur=f"Formation {code} introuvable"), 404
    return jsonify(f)


@app.get("/devis")
def devis():
    f = trouver(request.args.get("code", ""), lire_formations()[0])
    if f is None:
        return jsonify(erreur="Code de formation inconnu"), 404
    try:
        participants = int(request.args.get("participants", "1"))
        total = prix_total(float(f["prix"]), participants)
    except ValueError as e:
        return jsonify(erreur=str(e)), 400
    return jsonify(code=f["code"], participants=participants, total=total)


@app.get("/visites")
def visites():
    """Compteur de visites : partagé dans Redis si configuré, sinon propre à chaque conteneur."""
    global _visites_locales
    cache = client_cache()
    if cache is not None:
        try:
            return jsonify(visites=cache.incr("visites"), stockage="redis", pod=POD)
        except Exception:
            pass
    with _verrou:
        _visites_locales += 1
        n = _visites_locales
    return jsonify(visites=n, stockage="mémoire du conteneur", pod=POD)


@app.get("/config")
def config():
    """Configuration vue par l'application : variables, fichiers montés, présence d'un secret."""
    fichiers = {}
    if DOSSIER_CONFIG.is_dir():
        for chemin in sorted(DOSSIER_CONFIG.iterdir()):
            if not chemin.name.startswith(".") and chemin.is_file():
                fichiers[chemin.name] = chemin.read_text(encoding="utf-8")[:500]
    cle = os.getenv("API_KEY")
    return jsonify(
        pod=POD, version=VERSION, message=message_accueil(),
        niveau_journal=os.getenv("NIVEAU_JOURNAL", "INFO"),
        cle_api=f"définie ({len(cle)} caractères)" if cle else "absente",
        fichiers=fichiers,
    )


@app.get("/simuler-panne")
def simuler_panne():
    """Fait échouer la sonde de vivacité : Kubernetes redémarrera le conteneur."""
    FICHIER_PANNE.touch()
    return jsonify(message="Panne simulée : /health renvoie désormais 500", pod=POD)


@app.get("/charge")
def charge():
    """Consomme du processeur pendant ms millisecondes (au plus 2000) : utile pour l'autoscaling."""
    ms = min(max(int(request.args.get("ms", "200")), 0), 2000)
    fin = time.perf_counter() + ms / 1000
    while time.perf_counter() < fin:
        pass
    return jsonify(pod=POD, ms=ms)
