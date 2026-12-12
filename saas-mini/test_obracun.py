"""Testovi poslovne logike: primjer iz zadatka, granični slučaj i nevažeći unos."""

from decimal import Decimal as D

import pytest

from obracun import VARIJANTE, GreskaUnosa, formatiraj


def racun(sifra: str, **unos):
    return VARIJANTE[sifra].izracunaj(unos)


def detalj(rezultat, naziv_pocinje: str):
    return next(s.vrijednost for s in rezultat.detalji if s.naziv.startswith(naziv_pocinje))


# --- V01 ---------------------------------------------------------------

V01 = {"ucesnika": 20, "cijena": 25, "fiksni_trosak": 180, "trosak_po_ucesniku": 12}


def test_v01_primjer_visak_80_marza_16_uz_upozorenje():
    r = racun("V01", **V01)
    assert r.glavna.vrijednost == D("80")
    assert detalj(r, "Prihod") == D("500")
    assert detalj(r, "Rashodi") == D("420")
    assert detalj(r, "Marža") == D("16")
    assert len(r.upozorenja) == 1


def test_v01_granica_marza_tacno_20_nema_upozorenja():
    # prihod 500, rashodi 400 -> rezultat 100 -> marža 20%
    r = racun("V01", **{**V01, "fiksni_trosak": 160})
    assert detalj(r, "Marža") == D("20")
    assert r.upozorenja == ()


def test_v01_nulti_prihod_marza_nije_definisana():
    r = racun("V01", **{**V01, "cijena": 0})
    assert detalj(r, "Marža") is None
    assert r.upozorenja == ()


@pytest.mark.parametrize(
    "polje,vrijednost", [("ucesnika", 0), ("ucesnika", 2.5), ("cijena", -1), ("fiksni_trosak", -0.01)]
)
def test_v01_nevazeci_unos(polje, vrijednost):
    with pytest.raises(GreskaUnosa):
        racun("V01", **{**V01, polje: vrijednost})


# --- V02 ---------------------------------------------------------------


def test_v02_primjer_7_5_kg_je_13_km():
    assert racun("V02", tezina=7.5).glavna.vrijednost == D("13")


def test_v02_granica_tacno_5_kg_je_8_km():
    assert racun("V02", tezina=5).glavna.vrijednost == D("8")


def test_v02_proporcionalno_iznad_praga():
    assert racun("V02", tezina=5.1).glavna.vrijednost == D("8.2")


@pytest.mark.parametrize("tezina", [0, -1, 1000.01])
def test_v02_nevazeci_unos(tezina):
    with pytest.raises(GreskaUnosa):
        racun("V02", tezina=tezina)


# --- V03 ---------------------------------------------------------------


def test_v03_primjer_tri_dana_po_40_je_108_km():
    assert racun("V03", dana=3, cijena_po_danu=40).glavna.vrijednost == D("108")


def test_v03_granica_dva_dana_bez_popusta():
    assert racun("V03", dana=2, cijena_po_danu=40).glavna.vrijednost == D("80")


@pytest.mark.parametrize("dana,cijena", [(0, 40), (1.5, 40), (3, -5), (366, 40)])
def test_v03_nevazeci_unos(dana, cijena):
    with pytest.raises(GreskaUnosa):
        racun("V03", dana=dana, cijena_po_danu=cijena)


# --- V04 ---------------------------------------------------------------


def test_v04_primjer_sest_korisnika_je_50_km():
    r = racun("V04", korisnika=6)
    assert r.glavna.vrijednost == D("50")
    assert detalj(r, "Dodatni korisnici") == D("3")


def test_v04_granica_tacno_tri_korisnika_je_29_km():
    assert racun("V04", korisnika=3).glavna.vrijednost == D("29")


def test_v04_prvi_dodatni_korisnik():
    assert racun("V04", korisnika=4).glavna.vrijednost == D("36")


@pytest.mark.parametrize("korisnika", [0, -3, 2.5, 1001])
def test_v04_nevazeci_unos(korisnika):
    with pytest.raises(GreskaUnosa):
        racun("V04", korisnika=korisnika)


# --- V05 ---------------------------------------------------------------


def test_v05_primjer_150_stranica_je_27_50_km():
    assert racun("V05", stranica=150).glavna.vrijednost == D("27.5")


def test_v05_granica_tacno_100_stranica_je_20_km():
    assert racun("V05", stranica=100).glavna.vrijednost == D("20")


def test_v05_nula_stranica_je_nula():
    assert racun("V05", stranica=0).glavna.vrijednost == D("0")


@pytest.mark.parametrize("stranica", [-1, 10.5, 1_000_001])
def test_v05_nevazeci_unos(stranica):
    with pytest.raises(GreskaUnosa):
        racun("V05", stranica=stranica)


# --- V06 ---------------------------------------------------------------


def test_v06_primjer_trosak_225_prekoracenje_25():
    r = racun("V06", kilometara=300, smjestaj=120, budzet=200)
    assert r.glavna.vrijednost == D("225")
    assert detalj(r, "Prekoračenje") == D("25")
    assert len(r.upozorenja) == 1


def test_v06_granica_trosak_jednak_budzetu_nema_upozorenja():
    r = racun("V06", kilometara=300, smjestaj=120, budzet=225)
    assert detalj(r, "Prekoračenje") == D("0")
    assert r.upozorenja == ()


@pytest.mark.parametrize("polje", ["kilometara", "smjestaj", "budzet"])
def test_v06_nevazeci_unos(polje):
    with pytest.raises(GreskaUnosa):
        racun("V06", **{"kilometara": 300, "smjestaj": 120, "budzet": 200, polje: -1})


# --- Zajedničko ----------------------------------------------------------


def test_nedostajuci_unos_je_greska():
    with pytest.raises(GreskaUnosa):
        VARIJANTE["V04"].izracunaj({})


@pytest.mark.parametrize("nevazece", ["abc", float("nan"), float("inf"), True])
def test_neispravan_tip_ili_nekonacna_vrijednost(nevazece):
    with pytest.raises(GreskaUnosa):
        racun("V04", korisnika=nevazece)


@pytest.mark.parametrize(
    "vrijednost,ocekivano",
    [
        (D("1234.5"), "1.234,50"),
        (D("50"), "50"),
        (D("27.5"), "27,50"),
        (D("-25.5"), "-25,50"),
        (None, "nije definisano"),
    ],
)
def test_formatiranje(vrijednost, ocekivano):
    assert formatiraj(vrijednost) == ocekivano
