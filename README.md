# Kissakahvilasivusto

Tämä projekti on kissakahvilasivusto, jonka tarkoituksena on hallita varauksia, käyttäjiä ja
kommentteja. Sivuston avulla käyttäjät voivat tehdä varauksia, tarkastella niitä, muokata ja
poistaa varauksia, lisätä kommentteja sekä rekisteröityä ja kirjautua sisään.

## Käytetyt teknologiat

- **Python 3.12+**
- **Flask**: web-kehys palvelimen ja sivuston logiikan luomiseen.
- **SQLite**: tietokanta käyttäjille, varauksille, kommenteille ja luokille.
- **HTML + CSS**: sivuston rakenne ja yhtenäinen ulkoasu.
- **Werkzeug**: salasanojen turvallinen hashaus ja tarkistus.
- **Jinja2**: HTML-sivujen dynaaminen luominen Flaskin kanssa.

## Ominaisuudet

- Rekisteröityminen ja kirjautuminen.
- Salaisten tietojen katselu vain kirjautuneille käyttäjille.
- Varausten luonti, katselu, muokkaus ja poisto.
- Varausten luokittelu (esim. Huone: Eko, Tavallinen, Vippi).
- Varausten suodattaminen luokan perusteella.
- Varausten haku nimen, kissan tai luokan perusteella.
- Varauslistan sivutus.
- Kommenttien lisääminen, muokkaaminen ja poistaminen.
- Käyttäjäsivu, jolla näkyvät käyttäjän varaukset.
- Yhtenäinen layout-sivupohja ja tyylit.
- Selkeät suomenkieliset virheilmoitukset ja onnistumisilmoitukset.

## Turvallisuus

- Salasanat tallennetaan Werkzeugin `scrypt`-hashina.
- Kaikki SQL-kyselyt ovat parametrisoituja, joten SQL-injektio on estetty.
- Jinja2-escapetus estää XSS-hyökkäykset.
- Kaikissa lomakkeissa on CSRF-tunniste, joka tarkistetaan jokaisessa POST-pyynnössä.
- Dataa näyttävät sivut vaativat kirjautumisen.
- Käyttäjä voi muokata ja poistaa vain omia varauksiaan ja kommenttejaan.
- Syötteet validoidaan palvelimella ja kaikki virheet näytetään kerralla.

## Asennus

1. Kloonaa projekti:

   ```bash
   git clone <projekti-URL>
   cd tietokannatharjoitus
   ```

2. Luo virtuaaliympäristö ja asenna riippuvuudet:

   ```bash
   python -m venv venv
   ```

   Windows:

   ```powershell
   venv\Scripts\activate
   ```

   Linux/macOS:

   ```bash
   source venv/bin/activate
   ```

   Asenna riippuvuudet:

   ```bash
   pip install -r requirements.txt
   ```

3. Alusta tietokanta. Tietokantatiedostoa `database.db` ei ole valmiina repossa, vaan se
   luodaan `schema.sql`- ja `init.sql`-tiedostoista.

   Tavallisin tapa on käyttää `sqlite3`-komentorivityökalua ja `.read`-komentoa. Tämä
   toimii sekä PowerShellissä että cmd:ssä:

   ```bash
   sqlite3 database.db ".read schema.sql"
   sqlite3 database.db ".read init.sql"
   ```

   Bashissa ja cmd:ssä toimii myös perinteinen uudelleenohjaus:

   ```bash
   sqlite3 database.db < schema.sql
   sqlite3 database.db < init.sql
   ```

   Jos `sqlite3`-työkalua ei ole asennettuna, tietokannan voi luoda Pythonilla:

   ```powershell
   python -c "import sqlite3; con = sqlite3.connect('database.db'); con.executescript(open('schema.sql', encoding='utf-8').read()); con.executescript(open('init.sql', encoding='utf-8').read()); con.close()"
   ```

   Voit avata tietokannan interaktiiviseen SQLite-työkaluun komennolla:

   ```bash
   sqlite3 database.db
   ```

4. Käynnistä sovellus:

   ```bash
   python app.py
   ```

   Avaa selaimessa osoite <http://127.0.0.1:5000>.

## Testitunnus

`init.sql` luo valmiin testikäyttäjän:

- **Käyttäjätunnus:** `testi`
- **Salasana:** `salasana123`

Testikäyttäjällä voi kirjautua sisään ja testata varausten sekä kommenttien käsittelyä.

## Tietokannan uudelleenluonti

Jos haluat nollata tietokannan, pysäytä sovellus, poista `database.db` ja aja
tietokannan alustus uudelleen yllä olevilla komennoilla. `database.db` on lisätty
`.gitignore`-tiedostoon, joten sitä ei tallenneta repositorioon.

## Projektin rakenne

- `app.py` – Flask-sovellus ja reitit.
- `db.py` – tietokantayhteydet ja kyselyiden suorittaminen.
- `reservations.py` – varauksiin ja kommentteihin liittyvät tietokantakyselyt.
- `users.py` – käyttäjiin ja kirjautumiseen liittyvät tietokantakyselyt.
- `schema.sql` – tietokannan rakenne.
- `init.sql` – luokat ja testikäyttäjä.
- `templates/` – Jinja2-sivupohjat.
- `static/style.css` – sivuston tyylit.
