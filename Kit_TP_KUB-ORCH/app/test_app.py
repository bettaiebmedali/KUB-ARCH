import os
import tempfile

os.environ["FICHIER_PANNE"] = os.path.join(tempfile.mkdtemp(), "panne")

from app import FICHIER_PANNE, app  # noqa: E402

client = app.test_client()


def test_accueil():
    d = client.get("/").get_json()
    assert d["application"] == "catalogue" and "pod" in d


def test_health():
    assert client.get("/health").get_json() == {"status": "ok"}


def test_ready_sans_dependances():
    r = client.get("/ready")
    assert r.status_code == 200 and r.get_json()["base"] == "non configurée"


def test_formations_en_memoire():
    d = client.get("/formations").get_json()
    assert d["source"] == "memoire" and len(d["formations"]) == 3


def test_formation_inconnue():
    assert client.get("/formations/XXX").status_code == 404


def test_devis_groupe():
    assert client.get("/devis?code=K8S01&participants=3").get_json()["total"] == 5670.0


def test_devis_invalide():
    assert client.get("/devis?code=K8S01&participants=0").status_code == 400


def test_visites_locales():
    a = client.get("/visites").get_json()["visites"]
    assert client.get("/visites").get_json()["visites"] == a + 1


def test_config_sans_secret():
    assert client.get("/config").get_json()["cle_api"] == "absente"


def test_simuler_panne():
    assert client.get("/simuler-panne").status_code == 200
    assert client.get("/health").status_code == 500
    FICHIER_PANNE.unlink()
    assert client.get("/health").status_code == 200
