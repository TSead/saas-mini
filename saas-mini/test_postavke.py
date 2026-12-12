"""Testovi podesivih postavki (cijene i pragovi) i podataka za grafikone."""

from decimal import Decimal as D

import pytest

from grafikon import napravi_grafikon
from obracun import VARIJANTE, GreskaUnosa

UNOS = {
    "V01": {"ucesnika": 20, "cijena": 25, "fiksni_trosak": 180, "trosak_po_ucesniku": 12},
    "V02": {"tezina": 7.5},
    "V03": {"dana": 3, "cijena_po_danu": 40},
    "V04": {"korisnika": 6},
    "V05": {"stranica": 150},
    "V06": {"kilometara": 300, "smjestaj": 120, "budzet": 200},
}


# --- Postavke ------------------------------------------------------------


@pytest.mark.parametrize("sifra", UNOS)
def test_zadane_postavke_daju_isti_rezultat_kao_bez_postavki(sifra):
    v = VARIJANTE[sifra]
    assert v.izracunaj(UNOS[sifra], v.zadane_postavke()) == v.izracunaj(UNOS[sifra])


def test_v04_promijenjen_cjenovnik():
    # paket 40 KM za 5 korisnika, dodatni po 10 KM: 6 korisnika = 40 + 1*10
    r = VARIJANTE["V04"].izracunaj({"korisnika": 6}, {"cijena_paketa": 40, "ukljuceno": 5, "cijena_dodatnog": 10})
    assert r.glavna.vrijednost == D("50")
    assert "5 korisnika" in r.detalji[0].naziv


def test_v02_promijenjen_prag_tezine():
    # prag 10 kg: 7,5 kg je i dalje osnovna cijena
    r = VARIJANTE["V02"].izracunaj({"tezina": 7.5}, {"prag_tezine": 10})
    assert r.glavna.vrijednost == D("8")


def test_v01_promijenjen_prag_marze():
    # marža 16%: uz prag 10% nema upozorenja
    r = VARIJANTE["V01"].izracunaj(UNOS["V01"], {"prag_marze": 10})
    assert r.upozorenja == ()


def test_v03_popust_od_dva_dana():
    r = VARIJANTE["V03"].izracunaj({"dana": 2, "cijena_po_danu": 40}, {"prag_dana": 2, "popust": 25})
    assert r.glavna.vrijednost == D("60")


def test_v05_promijenjene_cijene():
    r = VARIJANTE["V05"].izracunaj({"stranica": 150}, {"prag_stranica": 50, "cijena_prvih": 1, "cijena_narednih": 0.5})
    assert r.glavna.vrijednost == D("100")


def test_v06_promijenjena_naknada():
    r = VARIJANTE["V06"].izracunaj(UNOS["V06"], {"naknada_po_km": 1})
    assert r.glavna.vrijednost == D("420")


@pytest.mark.parametrize(
    "sifra,postavka",
    [
        ("V01", {"prag_marze": 101}),
        ("V02", {"cijena_po_kg": -1}),
        ("V03", {"popust": 150}),
        ("V04", {"ukljuceno": 2.5}),
        ("V05", {"prag_stranica": -1}),
        ("V06", {"naknada_po_km": "abc"}),
    ],
)
def test_nevazece_postavke(sifra, postavka):
    with pytest.raises(GreskaUnosa):
        VARIJANTE[sifra].izracunaj(UNOS[sifra], postavka)


# --- Opisi prate postavke -------------------------------------------------


def test_zadani_opis_v04_je_tekst_iz_zadatka():
    assert VARIJANTE["V04"].opis_pravila() == (
        "Paket od 29 KM mjesečno uključuje 3 korisnika. Svaki dodatni korisnik košta 7 KM mjesečno."
    )


def test_opis_prati_promijenjene_postavke():
    opis = VARIJANTE["V04"].opis_pravila({"cijena_paketa": 49.5, "ukljuceno": 10, "cijena_dodatnog": 5})
    assert "49,50 KM" in opis and "10 korisnika" in opis and "5 KM" in opis


# --- Krivulje ------------------------------------------------------------


@pytest.mark.parametrize("sifra", UNOS)
def test_krivulja_sadrzi_trenutnu_tacku_i_sortirana_je(sifra):
    v = VARIJANTE[sifra]
    graf = v.krivulja(UNOS[sifra])
    xs = [x for x, _ in graf.tacke]
    assert xs == sorted(xs) and len(set(xs)) == len(xs)
    assert graf.trenutna in graf.tacke
    assert graf.trenutna[1] == v.izracunaj(UNOS[sifra]).glavna.vrijednost
    assert napravi_grafikon(graf).to_dict()  # grafikon se može sastaviti


def test_krivulja_v04_ima_prijelom_na_ukljucenim_korisnicima():
    graf = VARIJANTE["V04"].krivulja({"korisnika": 6})
    tacke = dict(graf.tacke)
    assert tacke[D("3")] == D("29") and tacke[D("4")] == D("36")


def test_krivulja_v02_sadrzi_prag_tezine():
    graf = VARIJANTE["V02"].krivulja({"tezina": 7.5})
    assert dict(graf.tacke)[D("5")] == D("8")


def test_krivulja_v01_ima_referencu_nula_i_tacku_pokrica():
    # tačka pokrića: 180 / (25 - 12) ≈ 13,8 učesnika -> 13 gubitak, 14 dobit
    graf = VARIJANTE["V01"].krivulja(UNOS["V01"])
    tacke = dict(graf.tacke)
    assert graf.referenca[0] == D("0")
    assert tacke[D("13")] < 0 < tacke[D("14")]


def test_krivulja_v06_referenca_je_budzet():
    assert VARIJANTE["V06"].krivulja(UNOS["V06"]).referenca == (D("200"), "Budžet")


def test_krivulja_ograniceni_broj_tacaka_i_za_veliki_unos():
    graf = VARIJANTE["V05"].krivulja({"stranica": 900_000})
    assert len(graf.tacke) <= 130
    assert graf.trenutna[0] == D("900000")


def test_krivulja_unos_na_maksimumu_ne_pada():
    graf = VARIJANTE["V04"].krivulja({"korisnika": 1000})
    assert graf.trenutna == (D("1000"), D("29") + 997 * D("7"))
