# IMAP Auto Responder (Example)

Detta är ett enkelt exempelverktyg som:

1. Hämtar olästa mejl från en IMAP-inkorg.
2. Klassificerar mejlet (prisfråga, tillgänglighet, avbokning, övrigt).
3. Genererar ett svar med mallar.
4. Skickar svar via SMTP **eller** kör i `dry-run` för säker testning.

## Snabbstart

### 1) Skapa miljövariabler (Hostinger + `hello@stockholmboattours.se`)

```bash
export IMAP_HOST="imap.hostinger.com"
export IMAP_USER="hello@stockholmboattours.se"
export IMAP_PASSWORD="ditt-lösenord"

export SMTP_HOST="smtp.hostinger.com"
export SMTP_PORT="465"
export SMTP_SECURITY="ssl"
export SMTP_USER="hello@stockholmboattours.se"
export SMTP_PASSWORD="ditt-lösenord"

export AGENT_FROM_NAME="Stockholm Boat Tours"
export AGENT_SIGNATURE="Vänliga hälsningar,\nStockholm Boat Tours"
```

### 2) Kör i säker test-läge (rekommenderat)

```bash
python3 src/email_auto_responder.py --dry-run --limit 10
```

> Tips: i `--dry-run` markeras mejl **inte** som lästa som standard.

### 3) Skicka svar på riktigt

```bash
python3 src/email_auto_responder.py --limit 10
```

## Hur det funkar

- Scriptet läser `UNSEEN` mejl i INBOX.
- Endast mejl med `text/plain` behandlas i detta exempel.
- Genererade svar skickas som `Re: <original subject>`.
- Efter riktig sändning markeras mejlet som `Seen`.
- Om du vill markera som läst även i testläge: `--mark-seen-in-dry-run`.

## Säkerhetsrekommendationer innan produktion

- Använd app-lösenord/OAuth istället för vanligt lösenord där det går.
- Lägg till manuell granskning för känsliga ärenden.
- Logga aldrig full persondata i klartext.
- Sätt upp whitelist/blacklist och rate limiting.

## Anpassning

Uppdatera funktionerna i `src/email_auto_responder.py`:

- `classify_email(...)`
- `build_reply(...)`

Där kan ni senare koppla in LLM/API istället för regelflödet.
