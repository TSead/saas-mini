"""Streamlit UI za mini SaaS kalkulatore V01-V06. Sva logika je u `obracun.py`."""

from datetime import datetime
from html import escape
from pathlib import Path

import streamlit as st

from baza import dohvati_historiju, povezi_bazu, sacuvaj_obracun
from grafikon import napravi_grafikon
from obracun import VARIJANTE, ZADANA_VARIJANTA, GreskaUnosa, Polje, Varijanta
from prikaz import greska_html, racun_html

# Postaviti kada repozitorij bude objavljen; link se prikazuje samo ako je zadan.
GITHUB_URL: str | None = None

STIL = Path(__file__).with_name("stil.css")


def kljuc_polja(varijanta: Varijanta, polje: Polje) -> str:
    return f"{varijanta.sifra}-{polje.kljuc}"  # stanje polja je odvojeno po varijanti


def prikazi_polje(varijanta: Varijanta, polje: Polje) -> float | int:
    """Prikaže number_input čije granice dolaze iz opisa polja."""
    tip = int if polje.cijeli_broj else float
    return st.number_input(
        f"{polje.naziv} ({polje.jedinica})",
        min_value=tip(polje.minimum),
        max_value=tip(polje.maksimum),
        value=tip(polje.zadano),
        step=tip(polje.korak),
        key=kljuc_polja(varijanta, polje),
    )


def vrati_zadano(varijanta: Varijanta) -> None:
    """Callback dugmeta: postavke se vraćaju na vrijednosti iz zadatka."""
    for polje in varijanta.postavke:
        tip = int if polje.cijeli_broj else float
        st.session_state[kljuc_polja(varijanta, polje)] = tip(polje.zadano)


def main() -> None:
    st.set_page_config(page_title="Mini SaaS kalkulatori", page_icon="🧾", layout="wide")
    st.markdown(f"<style>{STIL.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

    sifre = list(VARIJANTE)
    sifra = st.sidebar.radio(
        "Varijanta",
        sifre,
        index=sifre.index(ZADANA_VARIJANTA),
        format_func=lambda s: f"{s}  {VARIJANTE[s].naziv}",
    )
    varijanta = VARIJANTE[sifra]
    if GITHUB_URL:
        st.sidebar.link_button("Izvorni kod na GitHubu", GITHUB_URL)

    naslov_mjesto = st.empty()  # popunjava se nakon polja, jer opis ovisi o postavkama

    unos_kolona, racun_kolona = st.columns([5, 4], gap="large")
    with unos_kolona:
        unos = {p.kljuc: prikazi_polje(varijanta, p) for p in varijanta.polja}
        with st.expander("Postavke obračuna"):
            st.caption("Zadano je pravilo iz zadatka. Izmjene vrijede samo u ovom prozoru.")
            postavke = {p.kljuc: prikazi_polje(varijanta, p) for p in varijanta.postavke}
            st.button("Vrati zadano", on_click=vrati_zadano, args=(varijanta,), key=f"{sifra}-reset")

    try:
        opis = varijanta.opis_pravila(postavke)
    except GreskaUnosa:
        opis = varijanta.opis_pravila()
    naslov_mjesto.markdown(
        f'<div class="naslov"><span class="sifra">{escape(varijanta.sifra)}</span>'
        f"<h1>{escape(varijanta.naziv)}</h1></div>"
        f'<p class="opis">{escape(opis)}</p>',
        unsafe_allow_html=True,
    )

    vrijeme = datetime.now()
    graf = None
    with racun_kolona:
        try:
            rezultat = varijanta.izracunaj(unos, postavke)
            graf = varijanta.krivulja(unos, postavke)
        except GreskaUnosa as greska:
            st.markdown(greska_html(varijanta, str(greska), vrijeme), unsafe_allow_html=True)
        else:
            st.markdown(racun_html(varijanta, rezultat, vrijeme), unsafe_allow_html=True)
            if st.button("Sačuvaj obračun", key=f"{sifra}-sacuvaj", width="stretch"):
                try:
                    db = povezi_bazu()
                    sacuvaj_obracun(db, varijanta.sifra, unos, rezultat)
                    st.success("Obračun je sačuvan.")
                except Exception:
                    st.error("Spremanje nije uspjelo.")

    if graf is not None:
        st.markdown(f'<h2 class="graf-naslov">{escape(graf.naslov)}</h2>', unsafe_allow_html=True)
        st.altair_chart(napravi_grafikon(graf), width="stretch")

    st.subheader("Historija obračuna")
    try:
        db = povezi_bazu()
        zapisi = dohvati_historiju(db, varijanta.sifra, limit=20)
        if zapisi:
            st.dataframe(zapisi, width="stretch")
        else:
            st.info("Još nema sačuvanih obračuna za ovu varijantu.")
    except Exception:
        st.error("Historija trenutno nije dostupna.")


main()