# WEBM till MP4-konverterare (Python)

Ett litet program i Python för att konvertera `.webm` till `.mp4` med hjälp av `ffmpeg`.

## 1) Krav

- Python 3.10+
- `ffmpeg` installerat och tillgängligt i din `PATH`

### Installera ffmpeg

- **Windows**: `winget install ffmpeg` eller `choco install ffmpeg`
- **macOS**: `brew install ffmpeg`
- **Ubuntu/Debian**: `sudo apt install ffmpeg`

## 2) Kör programmet

### CLI (kommandorad)

```bash
python webm_to_mp4_converter.py input.webm
```

Valfria flaggor:

```bash
python webm_to_mp4_converter.py input.webm -o output.mp4 --overwrite --crf 20 --preset slow
```

### GUI (enkelt fönster)

```bash
python webm_to_mp4_converter.py --gui
```

Då kan du välja fil via knapp och konvertera direkt.

## 3) Tips om kvalitet

- Lägre `--crf` = bättre kvalitet men större fil (exempel: 18–23)
- `--preset slow` ger oftast mindre fil men tar längre tid
