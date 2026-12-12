# AGENTS.md

Streamlit aplikacija sa šest kalkulatora (V01–V06) za zadatak „Vježba 4“ (ETF). Nastavnik provjerava redovne,
granične i nevažeće unose na objavljenoj aplikaciji; vlasnik predaje varijantu V04. Pokretanje, testovi i
struktura fajlova su u `README.md`.

## Pravila

- **Logika živi u `obracun.py`** i ne uvozi Streamlit. UI (`app.py`) je generički i čita registar `VARIJANTE`.
  Nova varijanta: čista funkcija pravila, `Polje` za unos i postavke, unos u registar, testovi. UI ostaje isti.
- **Novac je `Decimal`.** Unos ulazi kao `Decimal(str(vrijednost))` (to radi `_validiraj`), jer `str` čuva
  decimalnu vrijednost koju je korisnik upisao, a `Decimal(float)` prenosi binarnu grešku.
- **Zadane postavke su brojevi iz zadatka** (29 KM/3 korisnika/7 KM, 8 KM/5 kg/2 KM itd.). Testni primjeri iz
  zadatka ostaju tačni sa zadanim vrijednostima; `test_postavke.py` to provjerava za svaku varijantu.
- **Tekst prati postavke.** Opis pravila i nazivi stavki na računu se grade iz vrijednosti postavki
  (`formatiraj`), pa promjena postavke mijenja i tekst.
- **Bosanski jezik** u UI-u, porukama i README-u; iznosi u formatu `1.234,50`.
- **HTML u `prikaz.py`** prolazi kroz `html.escape` i ostaje u jednom redu, jer Markdown uvučen red prikazuje
  kao blok koda.
- **Vizualni jezik je blagajnički račun** (tinta, žuta kao marker, crvena za grešku). Boje su varijable u
  `stil.css` i `.streamlit/config.toml`; nova stilizacija ih koristi.

## Zamke

- Ključevi widgeta nose šifru varijante (`V04-korisnika`), da stanje ne curi između varijanti. Opis u vrhu
  stranice se popunjava poslije polja (`st.empty`), jer ovisi o postavkama.
- `AppTest.set_value` ispod `min_value` polja se ignorira; nevažeći unos se zato testira nad `obracun.py`.
- Windows konzola koristi cp1252: skripte koje ispisuju bosanske znakove pokreni s `PYTHONIOENCODING=utf-8`.

## Objava

Aplikacija traži host koji pokreće Python proces (`streamlit run app.py`). Python 3.12 ili 3.13: lokalno je
3.14, a podrška ovisnosti za tako novu verziju se provjerava prije objave. `pytest` ostaje u
`requirements-dev.txt`, da produkcija instalira samo ono što pokreće aplikaciju.

## Gotovo je kad

`pytest` i `ruff check` prolaze, `ruff format` ne mijenja ništa, svaka varijanta ima test primjera iz zadatka, graničnog slučaja i nevažećeg unosa, a README
tabele (testni slučajevi, validacija, postavke) odgovaraju kodu.
