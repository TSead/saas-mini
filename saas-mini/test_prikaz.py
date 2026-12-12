"""Testovi HTML prikaza računa."""

from datetime import datetime

from obracun import VARIJANTE
from prikaz import greska_html, racun_html

VRIJEME = datetime(2026, 12, 12, 14, 25)


def test_racun_sadrzi_ukupno_stavke_i_vrijeme():
    v = VARIJANTE["V04"]
    html = racun_html(v, v.izracunaj({"korisnika": 6}), VRIJEME)
    assert "50<small>&nbsp;KM/mjesečno</small>" in html
    assert "Dodatni korisnici" in html
    assert "12.12.2026. 14:25" in html
    assert 'class="marker"' not in html


def test_upozorenje_se_prikazuje_kao_marker():
    v = VARIJANTE["V06"]
    html = racun_html(v, v.izracunaj({"kilometara": 300, "smjestaj": 120, "budzet": 200}), VRIJEME)
    assert 'class="marker"' in html
    assert "25 KM" in html


def test_greska_je_escapeovana():
    html = greska_html(VARIJANTE["V04"], "<script>alert(1)</script>", VRIJEME)
    assert "<script>" not in html
    assert "&lt;script&gt;" in html


def test_html_nema_uvucenih_redova():
    # Markdown bi uvučen red pretvorio u blok koda
    v = VARIJANTE["V01"]
    html = racun_html(
        v, v.izracunaj({"ucesnika": 20, "cijena": 25, "fiksni_trosak": 180, "trosak_po_ucesniku": 12}), VRIJEME
    )
    assert "\n" not in html
