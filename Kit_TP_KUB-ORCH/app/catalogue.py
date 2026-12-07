"""Règles métier du catalogue de formations (fil rouge des TP)."""

FORMATIONS = [
    {"code": "ANS01", "titre": "Ansible : automatiser l'exploitation", "prix": 1690, "duree_jours": 3},
    {"code": "DOC01", "titre": "Docker : les fondamentaux", "prix": 1490, "duree_jours": 2},
    {"code": "K8S01", "titre": "Kubernetes : orchestrer ses conteneurs", "prix": 2100, "duree_jours": 3},
]

SEUIL_GROUPE = 3      # remise à partir de 3 participants
REMISE_GROUPE = 10    # pourcentage de remise de groupe


def trouver(code, formations=FORMATIONS):
    """Renvoie la formation correspondant au code, ou None."""
    for f in formations:
        if f["code"] == code:
            return f
    return None


def prix_total(prix_unitaire, participants):
    """Prix total d'une inscription, avec remise de groupe."""
    if prix_unitaire < 0:
        raise ValueError("Le prix unitaire doit être positif")
    if participants < 1:
        raise ValueError("Il faut au moins un participant")
    total = prix_unitaire * participants
    if participants >= SEUIL_GROUPE:
        total = total * (100 - REMISE_GROUPE) / 100
    return round(total, 2)
