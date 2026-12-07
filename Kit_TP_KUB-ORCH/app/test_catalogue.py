import pytest

from catalogue import FORMATIONS, prix_total, trouver


def test_trouver():
    assert trouver("K8S01")["prix"] == 2100
    assert trouver("XXX") is None


def test_prix_sans_remise():
    assert prix_total(1000, 2) == 2000


def test_remise_de_groupe():
    assert prix_total(1000, 3) == 2700


def test_participants_invalides():
    with pytest.raises(ValueError):
        prix_total(1000, 0)
    assert len(FORMATIONS) == 3
