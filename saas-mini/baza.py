"""Rad sa Supabase PostgreSQL bazom (tabela public.obracuni)."""

from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal
from typing import Any

import streamlit as st
from supabase import Client, create_client

from obracun import Rezultat


def _u_json(vrijednost: Decimal | None) -> float | None:
    if vrijednost is None:
        return None
    return float(vrijednost)


def povezi_bazu() -> Client:
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])


def sacuvaj_obracun(
    db: Client,
    sifra_varijante: str,
    unos: Mapping[str, Any],
    rezultat: Rezultat,
) -> None:
    ulazi_json = {k: float(v) if isinstance(v, Decimal) else v for k, v in unos.items()}
    rezultati_json: dict[str, Any] = {
        rezultat.glavna.naziv: _u_json(rezultat.glavna.vrijednost),
        **{s.naziv: _u_json(s.vrijednost) for s in rezultat.detalji},
    }
    db.table("obracuni").insert(
        {
            "varijanta": sifra_varijante,
            "ulazi": ulazi_json,
            "rezultati": rezultati_json,
        }
    ).execute()


def dohvati_historiju(db: Client, sifra_varijante: str, limit: int = 20) -> list[dict[str, Any]]:
    odgovor = (
        db.table("obracuni")
        .select("*")
        .eq("varijanta", sifra_varijante)
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
    )
    return list(odgovor.data or [])