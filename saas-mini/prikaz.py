"""HTML prikaz rezultata kao blagajnički račun. Bez Streamlit ovisnosti, pa je testabilan.

Sav tekst prolazi kroz `html.escape`; HTML se gradi bez uvlačenja redova jer bi
Markdown četiri razmaka na početku reda protumačio kao blok koda.
"""

from datetime import datetime
from html import escape

from obracun import Rezultat, Stavka, Varijanta, formatiraj


def _iznos(stavka: Stavka) -> str:
    return f"{escape(formatiraj(stavka.vrijednost))}\u00a0{escape(stavka.jedinica)}".strip()


def _zaglavlje(varijanta: Varijanta, vrijeme: datetime) -> str:
    return (
        '<div class="zaglavlje">'
        f"<strong>{escape(varijanta.naziv)}</strong>"
        f"<span>{escape(varijanta.sifra)} · {vrijeme:%d.%m.%Y. %H:%M}</span>"
        "</div>"
    )


def racun_html(varijanta: Varijanta, rezultat: Rezultat, vrijeme: datetime) -> str:
    stavke = "".join(
        f'<div class="red"><span class="n">{escape(s.naziv)}</span>'
        f'<span class="d"></span><span class="v">{_iznos(s)}</span></div>'
        for s in rezultat.detalji
    )
    glavna = rezultat.glavna
    upozorenja = "".join(f'<p class="marker" role="alert">{escape(u)}</p>' for u in rezultat.upozorenja)
    return (
        '<div class="racun-okvir"><article class="racun" aria-label="Obračun">'
        + _zaglavlje(varijanta, vrijeme)
        + f'<div class="stavke">{stavke}</div>'
        + '<div class="ukupno">'
        + f"<span>{escape(glavna.naziv)}</span>"
        + f"<strong>{escape(formatiraj(glavna.vrijednost))}<small>&nbsp;{escape(glavna.jedinica)}</small></strong>"
        + "</div>"
        + upozorenja
        + "</article></div>"
    )


def greska_html(varijanta: Varijanta, poruka: str, vrijeme: datetime) -> str:
    return (
        '<div class="racun-okvir"><article class="racun storno" aria-label="Obračun nije moguć">'
        + _zaglavlje(varijanta, vrijeme)
        + '<p class="storno-naslov">Obračun nije moguć</p>'
        + f'<p class="storno-poruka" role="alert">{escape(poruka)}</p>'
        + "</article></div>"
    )
