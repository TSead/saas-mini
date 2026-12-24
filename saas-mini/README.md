# Mini SaaS kalkulatori (V01–V06)

Streamlit aplikacija sa šest kalkulatora. Varijanta se bira u bočnoj traci, a zadana je **V04 – Softverska pretplata**.
Svaka varijanta prikazuje naziv, šifru, polja za unos s jedinicama mjere i rezultat, koji se preračunava pri svakoj promjeni unosa.
Nevažeći unos je spriječen granicama polja, a logika dodatno vraća jasnu poruku o grešci.
Cijene i pragovi iz pravila se mogu mijenjati u postavkama, a uz svaki račun je i grafikon.

## Struktura projekta

| Fajl | Namjena |
|------|---------|
| `app.py` | Streamlit UI (izbor varijante, polja, postavke, račun, grafikon) |
| `obracun.py` | Pravila obračuna, validacija, postavke i podaci za grafikone (bez Streamlit ovisnosti) |
| `prikaz.py` | HTML računa i poruke o grešci |
| `grafikon.py` | Altair grafikon |
| `stil.css` | Stil aplikacije (fontovi se učitavaju s Google Fonts; bez njih se koristi sistemski font) |
| `.streamlit/config.toml` | Boje i tema |
| `test_obracun.py`, `test_postavke.py`, `test_prikaz.py` | Testovi |
| `requirements.txt` | Ovisnosti za pokretanje (`streamlit`) |
| `requirements-dev.txt` | Ovisnosti za razvoj (`pytest`, `ruff`) |
| `ruff.toml` | Pravila lintera i formatiranja |

## Pokretanje lokalno

```bash
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
streamlit run app.py
```

## Testovi (za developere)

```bash
pytest
ruff check
ruff format --check
```

Logika je u `obracun.py` (bez Streamlit ovisnosti), UI u `app.py`, HTML računa u `prikaz.py`, grafikoni u `grafikon.py`
i stil u `stil.css`. Testovi su u `test_obracun.py` (pravila i validacija), `test_postavke.py` (postavke i krivulje)
i `test_prikaz.py` (HTML računa). Za produkciju je dovoljan `requirements.txt` (samo `streamlit`).

## Postavke obračuna i grafikoni

- U odjeljku **Postavke obračuna** može se promijeniti svaka cijena i prag iz pravila (npr. u V04 cijena paketa,
  broj uključenih korisnika i cijena dodatnog korisnika). Zadane vrijednosti su one iz zadatka, a dugme
  **Vrati zadano** ih vraća. Izmjene vrijede samo u prozoru korisnika koji ih je napravio. Opis pravila i nazivi stavki na računu
  prate promijenjene vrijednosti.
- Ispod računa je grafikon rezultata za niz vrijednosti glavnog polja, s trenutnim unosom označenim žutom tačkom
  (V01: tačka pokrića troškova, V06: crta budžeta).

## Testni slučajevi

Za svaku varijantu: primjer iz zadatka i granični slučaj.

| Var. | Test | Ulaz | Očekivani rezultat |
|------|------|------|--------------------|
| V01 | primjer | 20 učesnika, 25 KM, fiksni trošak 180 KM, 12 KM po učesniku | rezultat 80 KM, marža 16% + upozorenje |
| V01 | granica | isto, ali fiksni trošak 160 KM | rezultat 100 KM, marža 20%, bez upozorenja |
| V02 | primjer | 7,5 kg | 13 KM |
| V02 | granica | 5 kg | 8 KM |
| V03 | primjer | 3 dana po 40 KM | 108 KM |
| V03 | granica | 2 dana po 40 KM | 80 KM (bez popusta) |
| V04 | primjer | 6 korisnika | 50 KM mjesečno |
| V04 | granica | 3 korisnika | 29 KM mjesečno |
| V05 | primjer | 150 stranica | 27,50 KM |
| V05 | granica | 100 stranica | 20 KM |
| V06 | primjer | 300 km, smještaj 120 KM, budžet 200 KM | trošak 225 KM, prekoračenje 25 KM + upozorenje |
| V06 | granica | 300 km, smještaj 120 KM, budžet 225 KM | trošak 225 KM, prekoračenje 0, bez upozorenja |

## Validacija unosa

| Var. | Polje | Dozvoljeno |
|------|-------|------------|
| V01 | učesnici | cijeli broj 1–10.000 |
| V01 | cijena, fiksni trošak, trošak po učesniku | 0–1.000.000 KM |
| V02 | težina | 0,01–1.000 kg |
| V03 | dani | cijeli broj 1–365 |
| V03 | cijena po danu | 0–1.000.000 KM |
| V04 | korisnici | cijeli broj 1–1.000 |
| V05 | stranice | cijeli broj 0–1.000.000 |
| V06 | kilometri | 0–100.000 km |
| V06 | smještaj, budžet | 0–1.000.000 KM |

Kad je prihod u V01 jednak 0, marža se prikazuje kao „nije definisano“.

## Postavke obračuna: zadane vrijednosti i raspon

Zadane vrijednosti su pravila iz zadatka. Iste granice vrijede i za postavke.

| Var. | Postavka | Zadano | Dozvoljeno |
|------|----------|--------|------------|
| V01 | prag marže za upozorenje | 20% | 0–100% |
| V02 | osnovna cijena dostave | 8 KM | 0–1.000.000 KM |
| V02 | težina uključena u osnovnu cijenu | 5 kg | 0–1.000 kg |
| V02 | doplata po kilogramu iznad praga | 2 KM | 0–1.000.000 KM |
| V03 | popust od broja dana | 3 dana | cijeli broj 1–365 |
| V03 | popust | 10% | 0–100% |
| V04 | cijena paketa mjesečno | 29 KM | 0–1.000.000 KM |
| V04 | korisnika u paketu | 3 | cijeli broj 0–1.000 |
| V04 | cijena dodatnog korisnika | 7 KM | 0–1.000.000 KM |
| V05 | stranica po višoj cijeni | 100 | cijeli broj 0–1.000.000 |
| V05 | cijena prvih stranica | 0,20 KM | 0–1.000.000 KM |
| V05 | cijena narednih stranica | 0,15 KM | 0–1.000.000 KM |
| V06 | naknada po kilometru | 0,35 KM | 0–1.000.000 KM |

## Baza podataka (Supabase / PostgreSQL)

Aplikacija koristi Supabase PostgreSQL bazu podataka za trajno spremanje obračuna i prikaz historije posljednjih 20 zapisa (od najnovijeg prema najstarijem). Struktura tabele `public.obracuni` nalazi se u datoteci `schema.sql`:

- `id` — automatski generisani primarni ključ (`bigint`)
- `created_at` — vrijeme spremanja obračuna (`timestamptz`, UTC)
- `varijanta` — šifra varijante (npr. `V04`)
- `ulazi` — JSONB objekt s ulaznim podacima (za V04: `{"korisnika": 6}`)
- `rezultati` — JSONB objekt s izračunatim vrijednostima (mjesečna cijena i stavke obračuna)

Row Level Security (RLS) je uključen na tabeli bez javnih politika pristupa. Pristup bazi se vrši isključivo sa serverske strane putem Streamlit Cloud Secrets postavki (`SUPABASE_URL` i `SUPABASE_KEY`). Tajni ključevi se ne čuvaju u repozitoriju.

*(Napomena: u `schema.sql` su eksplicitno dodane minimalne `SELECT` i `INSERT` dozvole za `service_role` kako bi serverski ključ mogao raditi s tabelom dok RLS ostaje uključen.)*

## Rezultati testova (V04 — Softverska pretplata)

| Testni slučaj | Ulaz (`korisnika`) | Očekivani rezultat | Status |
| :--- | :--- | :--- | :--- |
| Redovni primjer | `6` | `50 KM/mjesečno` | Prošlo — spremljeno i vidljivo u historiji i Table Editoru |
| Granični slučaj | `3` | `29 KM/mjesečno` | Prošlo — spremljeno i vidljivo na vrhu historije |
| Nevažeći unos | `0`, `-3`, `2.5` | Poruka o grešci, bez upisa u bazu | Prošlo — zapis nije kreiran |

Trajnost podataka je provjerena otvaranjem objavljene aplikacije u privatnom prozoru preglednika bez prijave: sačuvani obračuni ostaju dostupni u tabeli historije.

## Objava

Aplikacija se može hostati na bilo kojem servisu koji pokreće Python proces (`streamlit run app.py`).
Preporučeni je Python 3.12 ili 3.13. Link „Izvorni kod na GitHubu“ se pojavi kad se postavi `GITHUB_URL` u `app.py`.
Za pokretanje su potrebni svi fajlovi iz tabele „Struktura projekta“, osim razvojnih (`requirements-dev.txt`, testovi),
a bez `.venv`.
