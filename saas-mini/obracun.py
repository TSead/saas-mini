"""Poslovna logika mini SaaS kalkulatora (V01-V06).

Modul ne ovisi o Streamlitu: sva pravila obračuna i validacije mogu se
testirati običnim pytest-om. Novcem se računa isključivo preko `Decimal`
da se izbjegnu greške zaokruživanja binarnih decimalnih brojeva.

Svaka varijanta ima dvije grupe polja: `polja` (unos korisnika) i `postavke`
(cijene i pragovi iz pravila). Zadane postavke su vrijednosti iz zadatka, a
korisnik ih može promijeniti bez izmjene koda.

Dodavanje nove varijante svodi se na: napisati čistu funkciju pravila, opisati
polja i postavke (`Polje`) i registrirati je u `VARIJANTE`.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

D = Decimal
DVA_DECIMALE = D("0.01")
BROJ_TACAKA = 60  # okvirni broj tačaka krivulje na grafikonu


class GreskaUnosa(ValueError):
    """Unos je izvan dozvoljenog raspona ili neispravnog tipa.

    Poruka je namijenjena krajnjem korisniku i može se direktno prikazati.
    """


# --------------------------------------------------------------------------
# Modeli
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Polje:
    """Opis jednog ulaznog polja ili postavke: služi i za UI i za validaciju."""

    kljuc: str
    naziv: str
    jedinica: str
    minimum: Decimal
    maksimum: Decimal
    korak: Decimal
    zadano: Decimal
    cijeli_broj: bool = False


@dataclass(frozen=True)
class Stavka:
    """Jedan red rezultata. `vrijednost` je None kada nije definisana."""

    naziv: str
    vrijednost: Decimal | None
    jedinica: str


@dataclass(frozen=True)
class Rezultat:
    glavna: Stavka
    detalji: tuple[Stavka, ...] = ()
    upozorenja: tuple[str, ...] = ()


@dataclass(frozen=True)
class Graf:
    """Krivulja rezultata po jednom ulaznom polju, s trenutnom tačkom."""

    naslov: str
    x_naziv: str
    y_naziv: str
    tacke: tuple[tuple[Decimal, Decimal], ...]
    trenutna: tuple[Decimal, Decimal]
    referenca: tuple[Decimal, str] | None = None  # (vrijednost na y osi, naziv)


@dataclass(frozen=True)
class GrafOpis:
    """Kako se za varijantu crta krivulja."""

    naslov: str
    x_kljuc: str  # polje koje se mijenja duž x ose
    min_hi: Decimal  # najmanja desna granica x ose
    prijelomi: tuple[str, ...] = ()  # postavke čije vrijednosti su prijelomne tačke
    referenca: Callable[[Mapping[str, Decimal]], tuple[Decimal, str]] | None = None


@dataclass(frozen=True)
class Varijanta:
    sifra: str
    naziv: str
    opis: Callable[[Mapping[str, Decimal]], str]
    polja: tuple[Polje, ...]
    postavke: tuple[Polje, ...]
    pravilo: Callable[..., Rezultat]
    graf: GrafOpis | None = None

    def zadane_postavke(self) -> dict[str, Decimal]:
        return {p.kljuc: p.zadano for p in self.postavke}

    def vrijednosti_postavki(self, postavke: Mapping[str, Any] | None = None) -> dict[str, Decimal]:
        """Validirane postavke; one koje nisu zadane imaju vrijednost iz zadatka."""
        postavke = postavke or {}
        return {p.kljuc: _validiraj(p, postavke.get(p.kljuc, p.zadano)) for p in self.postavke}

    def opis_pravila(self, postavke: Mapping[str, Any] | None = None) -> str:
        return self.opis(self.vrijednosti_postavki(postavke))

    def _vrijednosti(self, unos: Mapping[str, Any], postavke: Mapping[str, Any] | None) -> dict[str, Decimal]:
        vrijednosti = {p.kljuc: _validiraj(p, unos.get(p.kljuc)) for p in self.polja}
        return {**vrijednosti, **self.vrijednosti_postavki(postavke)}

    def izracunaj(self, unos: Mapping[str, Any], postavke: Mapping[str, Any] | None = None) -> Rezultat:
        """Validira unos i postavke prema opisu polja i primijeni pravilo obračuna."""
        return self.pravilo(**self._vrijednosti(unos, postavke))

    def krivulja(self, unos: Mapping[str, Any], postavke: Mapping[str, Any] | None = None) -> Graf | None:
        """Isto pravilo izračunato za niz vrijednosti jednog polja (podaci za grafikon)."""
        if self.graf is None:
            return None
        opis = self.graf
        vr = self._vrijednosti(unos, postavke)
        polje = next(p for p in self.polja if p.kljuc == opis.x_kljuc)
        trenutno = vr[opis.x_kljuc]
        gornja = min(max(trenutno * 2, opis.min_hi), polje.maksimum)
        xs = _osa(polje.minimum, gornja, polje.cijeli_broj, [trenutno, *(vr[k] for k in opis.prijelomi)])
        glavna = self.pravilo(**vr).glavna
        tacke = tuple((x, _iznos_glavne(self.pravilo(**{**vr, opis.x_kljuc: x}))) for x in xs)
        return Graf(
            naslov=opis.naslov,
            x_naziv=f"{polje.naziv} ({polje.jedinica})",
            y_naziv=f"{glavna.naziv} ({glavna.jedinica})",
            tacke=tacke,
            trenutna=(trenutno, _iznos_glavne(self.pravilo(**vr))),
            referenca=opis.referenca(vr) if opis.referenca else None,
        )


def _iznos_glavne(rezultat: Rezultat) -> Decimal:
    """Glavna stavka svih pravila ima vrijednost; None je moguć samo u detaljima (npr. marža)."""
    vrijednost = rezultat.glavna.vrijednost
    if vrijednost is None:
        raise ValueError("Glavna stavka rezultata mora imati vrijednost.")
    return vrijednost


def _osa(donja: Decimal, gornja: Decimal, cijeli: bool, dodatne: list[Decimal]) -> list[Decimal]:
    """Vrijednosti x ose: ravnomjerna mreža plus trenutna vrijednost i prijelomne tačke."""
    if cijeli:
        raspon = int(gornja - donja)
        korak = max(1, -(-raspon // BROJ_TACAKA))
        xs = {donja + i * korak for i in range(raspon // korak + 1)}
    else:
        xs = {zaokruzi(donja + (gornja - donja) * i / BROJ_TACAKA) for i in range(BROJ_TACAKA + 1)}
    xs |= {x for x in dodatne if donja <= x <= gornja}
    return sorted(xs)


# --------------------------------------------------------------------------
# Validacija i formatiranje
# --------------------------------------------------------------------------


def _validiraj(polje: Polje, sirova: Any) -> Decimal:
    if sirova is None or isinstance(sirova, bool):
        raise GreskaUnosa(f"Polje „{polje.naziv}“ je obavezno.")
    try:
        # str() sprječava da float 0.1 postane 0.1000000000000000055...
        vrijednost = D(str(sirova))
    except Exception as exc:  # decimal.InvalidOperation i sl.
        raise GreskaUnosa(f"Polje „{polje.naziv}“ mora biti broj.") from exc
    if not vrijednost.is_finite():
        raise GreskaUnosa(f"Polje „{polje.naziv}“ mora biti konačan broj.")
    if polje.cijeli_broj and vrijednost != vrijednost.to_integral_value():
        raise GreskaUnosa(f"Polje „{polje.naziv}“ mora biti cijeli broj.")
    if not polje.minimum <= vrijednost <= polje.maksimum:
        raise GreskaUnosa(
            f"Polje „{polje.naziv}“ mora biti između "
            f"{formatiraj(polje.minimum)} i {formatiraj(polje.maksimum)} {polje.jedinica}."
        )
    return vrijednost


def zaokruzi(iznos: Decimal) -> Decimal:
    return iznos.quantize(DVA_DECIMALE, rounding=ROUND_HALF_UP)


def formatiraj(vrijednost: Decimal | None) -> str:
    """Bosanski zapis: tačka za hiljade, zarez za decimale (1.234,50)."""
    if vrijednost is None:
        return "nije definisano"
    broj = zaokruzi(vrijednost)
    if broj == broj.to_integral_value():
        return f"{int(broj):,}".replace(",", ".")
    cijeli, decimale = f"{abs(broj):,.2f}".split(".")
    predznak = "-" if broj < 0 else ""
    return f"{predznak}{cijeli.replace(',', '.')},{decimale}"


# --------------------------------------------------------------------------
# Pravila obračuna (čiste funkcije)
# --------------------------------------------------------------------------


def isplativost_seminara(
    ucesnika: Decimal,
    cijena: Decimal,
    fiksni_trosak: Decimal,
    trosak_po_ucesniku: Decimal,
    prag_marze: Decimal,
) -> Rezultat:
    prihod = ucesnika * cijena
    rashodi = fiksni_trosak + ucesnika * trosak_po_ucesniku
    rezultat = prihod - rashodi
    marza = zaokruzi(rezultat / prihod * 100) if prihod > 0 else None

    upozorenja: list[str] = []
    if marza is not None and marza < prag_marze:
        upozorenja.append(f"Marža je ispod {formatiraj(prag_marze)}%.")
    return Rezultat(
        glavna=Stavka("Rezultat (višak/manjak)", rezultat, "KM"),
        detalji=(
            Stavka("Prihod", prihod, "KM"),
            Stavka("Rashodi", rashodi, "KM"),
            Stavka("Marža", marza, "%"),
        ),
        upozorenja=tuple(upozorenja),
    )


def cijena_dostave(tezina: Decimal, osnovna_cijena: Decimal, prag_tezine: Decimal, cijena_po_kg: Decimal) -> Rezultat:
    visak = max(D("0"), tezina - prag_tezine)
    dodatak = visak * cijena_po_kg
    prag = formatiraj(prag_tezine)
    return Rezultat(
        glavna=Stavka("Cijena dostave", osnovna_cijena + dodatak, "KM"),
        detalji=(
            Stavka(f"Osnovna cijena (do {prag} kg)", osnovna_cijena, "KM"),
            Stavka(f"Težina iznad {prag} kg", visak, "kg"),
            Stavka("Doplata za višak težine", dodatak, "KM"),
        ),
    )


def najam_opreme(dana: Decimal, cijena_po_danu: Decimal, prag_dana: Decimal, popust: Decimal) -> Rezultat:
    osnovica = dana * cijena_po_danu
    iznos_popusta = osnovica * popust / 100 if dana >= prag_dana else D("0")
    return Rezultat(
        glavna=Stavka("Ukupna cijena", osnovica - iznos_popusta, "KM"),
        detalji=(
            Stavka("Cijena bez popusta", osnovica, "KM"),
            Stavka(f"Popust ({formatiraj(popust)}% za {formatiraj(prag_dana)}+ dana)", iznos_popusta, "KM"),
        ),
    )


def softverska_pretplata(
    korisnika: Decimal, cijena_paketa: Decimal, ukljuceno: Decimal, cijena_dodatnog: Decimal
) -> Rezultat:
    dodatnih = max(D("0"), korisnika - ukljuceno)
    dodatno = dodatnih * cijena_dodatnog
    return Rezultat(
        glavna=Stavka("Mjesečna cijena", cijena_paketa + dodatno, "KM/mjesečno"),
        detalji=(
            Stavka(f"Osnovni paket ({formatiraj(ukljuceno)} korisnika)", cijena_paketa, "KM"),
            Stavka("Dodatni korisnici", dodatnih, "korisnika"),
            Stavka("Cijena dodatnih korisnika", dodatno, "KM"),
        ),
    )


def trosak_stampe(
    stranica: Decimal, prag_stranica: Decimal, cijena_prvih: Decimal, cijena_narednih: Decimal
) -> Rezultat:
    prvih = min(stranica, prag_stranica)
    narednih = stranica - prvih
    return Rezultat(
        glavna=Stavka("Trošak štampe", prvih * cijena_prvih + narednih * cijena_narednih, "KM"),
        detalji=(
            Stavka(
                f"Prvih {formatiraj(prag_stranica)} stranica ({formatiraj(cijena_prvih)} KM)",
                prvih * cijena_prvih,
                "KM",
            ),
            Stavka(f"Naredne stranice ({formatiraj(cijena_narednih)} KM)", narednih * cijena_narednih, "KM"),
        ),
    )


def budzet_sluzbenog_puta(kilometara: Decimal, smjestaj: Decimal, budzet: Decimal, naknada_po_km: Decimal) -> Rezultat:
    prijevoz = kilometara * naknada_po_km
    ukupno = prijevoz + smjestaj
    prekoracenje = max(D("0"), ukupno - budzet)
    upozorenja = (f"Trošak premašuje budžet za {formatiraj(prekoracenje)} KM.",) if prekoracenje else ()
    return Rezultat(
        glavna=Stavka("Ukupan trošak", ukupno, "KM"),
        detalji=(
            Stavka(f"Naknada za kilometražu ({formatiraj(naknada_po_km)} KM/km)", prijevoz, "KM"),
            Stavka("Smještaj", smjestaj, "KM"),
            Stavka("Prekoračenje budžeta", prekoracenje, "KM"),
        ),
        upozorenja=upozorenja,
    )


# --------------------------------------------------------------------------
# Registar varijanti
# --------------------------------------------------------------------------

NOVAC_MAX = D("1000000")


def _novac(kljuc: str, naziv: str, zadano: str, korak: str = "0.5", jedinica: str = "KM") -> Polje:
    return Polje(kljuc, naziv, jedinica, D("0"), NOVAC_MAX, D(korak), D(zadano))


def _postotak(kljuc: str, naziv: str, zadano: str) -> Polje:
    return Polje(kljuc, naziv, "%", D("0"), D("100"), D("1"), D(zadano))


def _f(v: Decimal) -> str:
    return formatiraj(v)


VARIJANTE: dict[str, Varijanta] = {
    v.sifra: v
    for v in (
        Varijanta(
            "V01",
            "Isplativost seminara",
            lambda c: (
                "Prihod = učesnici × cijena. Rashodi = fiksni trošak + učesnici × trošak po učesniku. "
                f"Marža = rezultat ÷ prihod × 100; upozorenje ispod {_f(c['prag_marze'])}%."
            ),
            (
                Polje("ucesnika", "Broj učesnika", "učesnika", D("1"), D("10000"), D("1"), D("20"), True),
                _novac("cijena", "Cijena po učesniku", "25"),
                _novac("fiksni_trosak", "Fiksni trošak", "180"),
                _novac("trosak_po_ucesniku", "Trošak po učesniku", "12"),
            ),
            (_postotak("prag_marze", "Prag marže za upozorenje", "20"),),
            isplativost_seminara,
            GrafOpis(
                "Rezultat po broju učesnika", "ucesnika", D("40"), referenca=lambda _: (D("0"), "Pokriće troškova")
            ),
        ),
        Varijanta(
            "V02",
            "Cijena dostave",
            lambda c: (
                f"Paket do {_f(c['prag_tezine'])} kg košta {_f(c['osnovna_cijena'])} KM. "
                f"Iznad {_f(c['prag_tezine'])} kg naplaćuje se {_f(c['cijena_po_kg'])} KM po kilogramu, "
                "proporcionalno težini."
            ),
            (Polje("tezina", "Težina paketa", "kg", D("0.01"), D("1000"), D("0.1"), D("7.5")),),
            (
                _novac("osnovna_cijena", "Osnovna cijena dostave", "8"),
                Polje("prag_tezine", "Težina uključena u osnovnu cijenu", "kg", D("0"), D("1000"), D("0.5"), D("5")),
                _novac("cijena_po_kg", "Doplata po kilogramu iznad praga", "2"),
            ),
            cijena_dostave,
            GrafOpis("Cijena po težini paketa", "tezina", D("10"), prijelomi=("prag_tezine",)),
        ),
        Varijanta(
            "V03",
            "Najam opreme",
            lambda c: (
                "Ukupno = broj dana × cijena po danu. "
                f"Za {_f(c['prag_dana'])} ili više dana cijena se umanjuje za {_f(c['popust'])}%."
            ),
            (
                Polje("dana", "Broj dana", "dana", D("1"), D("365"), D("1"), D("3"), True),
                _novac("cijena_po_danu", "Cijena po danu", "40"),
            ),
            (
                Polje("prag_dana", "Popust od broja dana", "dana", D("1"), D("365"), D("1"), D("3"), True),
                _postotak("popust", "Popust", "10"),
            ),
            najam_opreme,
            GrafOpis("Ukupna cijena po broju dana", "dana", D("10"), prijelomi=("prag_dana",)),
        ),
        Varijanta(
            "V04",
            "Softverska pretplata",
            lambda c: (
                f"Paket od {_f(c['cijena_paketa'])} KM mjesečno uključuje {_f(c['ukljuceno'])} korisnika. "
                f"Svaki dodatni korisnik košta {_f(c['cijena_dodatnog'])} KM mjesečno."
            ),
            (Polje("korisnika", "Broj korisnika", "korisnika", D("1"), D("1000"), D("1"), D("6"), True),),
            (
                _novac("cijena_paketa", "Cijena paketa mjesečno", "29", jedinica="KM/mjesečno"),
                Polje("ukljuceno", "Korisnika u paketu", "korisnika", D("0"), D("1000"), D("1"), D("3"), True),
                _novac("cijena_dodatnog", "Cijena dodatnog korisnika", "7", jedinica="KM/mjesečno"),
            ),
            softverska_pretplata,
            GrafOpis("Mjesečna cijena po broju korisnika", "korisnika", D("10"), prijelomi=("ukljuceno",)),
        ),
        Varijanta(
            "V05",
            "Trošak štampe",
            lambda c: (
                f"Prvih {_f(c['prag_stranica'])} stranica košta {_f(c['cijena_prvih'])} KM po stranici, "
                f"svaka naredna {_f(c['cijena_narednih'])} KM."
            ),
            (Polje("stranica", "Broj stranica", "stranica", D("0"), D("1000000"), D("1"), D("150"), True),),
            (
                Polje(
                    "prag_stranica",
                    "Stranica po višoj cijeni",
                    "stranica",
                    D("0"),
                    D("1000000"),
                    D("1"),
                    D("100"),
                    True,
                ),
                _novac("cijena_prvih", "Cijena prvih stranica", "0.20", "0.05"),
                _novac("cijena_narednih", "Cijena narednih stranica", "0.15", "0.05"),
            ),
            trosak_stampe,
            GrafOpis("Trošak po broju stranica", "stranica", D("300"), prijelomi=("prag_stranica",)),
        ),
        Varijanta(
            "V06",
            "Budžet službenog puta",
            lambda c: (
                f"Trošak = {_f(c['naknada_po_km'])} KM po kilometru + smještaj. "
                "Ako premaši budžet, prikazuje se prekoračenje."
            ),
            (
                Polje("kilometara", "Pređeni kilometri", "km", D("0"), D("100000"), D("1"), D("300")),
                _novac("smjestaj", "Trošak smještaja", "120"),
                _novac("budzet", "Budžet", "200"),
            ),
            (_novac("naknada_po_km", "Naknada po kilometru", "0.35", "0.05", "KM/km"),),
            budzet_sluzbenog_puta,
            GrafOpis(
                "Ukupan trošak po kilometrima", "kilometara", D("600"), referenca=lambda v: (v["budzet"], "Budžet")
            ),
        ),
    )
}

ZADANA_VARIJANTA = "V04"
