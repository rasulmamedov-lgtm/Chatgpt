#!/usr/bin/env python3
"""Enkel WEBM -> MP4-konverterare med både CLI och GUI.

Kräver att ffmpeg är installerat och finns i PATH.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def check_ffmpeg() -> str:
    """Returnerar sökvägen till ffmpeg eller avslutar med felmeddelande."""
    ffmpeg_path = shutil.which("ffmpeg")
    if ffmpeg_path:
        return ffmpeg_path

    print(
        "Fel: ffmpeg hittades inte i PATH.\n"
        "Installera ffmpeg först:\n"
        "- Windows: choco install ffmpeg eller winget install ffmpeg\n"
        "- macOS: brew install ffmpeg\n"
        "- Linux: sudo apt install ffmpeg",
        file=sys.stderr,
    )
    sys.exit(1)


def convert_webm_to_mp4(
    source: Path,
    output: Path | None = None,
    overwrite: bool = False,
    crf: int = 23,
    preset: str = "medium",
) -> Path:
    """Konverterar en WEBM-fil till MP4 med ffmpeg.

    Args:
        source: Sökväg till .webm-fil.
        output: Valfri sökväg till utfilen. Standard: samma namn med .mp4.
        overwrite: Om befintlig fil ska skrivas över.
        crf: Kvalitet (lägre = bättre kvalitet, större fil).
        preset: Hastighet/kompressionsprofil för libx264.

    Returns:
        Path till skapad MP4-fil.
    """
    ffmpeg = check_ffmpeg()

    if not source.exists():
        raise FileNotFoundError(f"Källfilen finns inte: {source}")

    if source.suffix.lower() != ".webm":
        raise ValueError(f"Filen är inte .webm: {source}")

    destination = output if output else source.with_suffix(".mp4")

    cmd = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y" if overwrite else "-n",
        "-i",
        str(source),
        "-c:v",
        "libx264",
        "-preset",
        preset,
        "-crf",
        str(crf),
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        str(destination),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"Konverteringen misslyckades för {source.name}:\n{result.stderr.strip()}"
        )

    return destination


def run_gui() -> None:
    """Startar ett enkelt GUI med Tkinter för filval och konvertering."""
    import tkinter as tk
    from tkinter import filedialog, messagebox

    check_ffmpeg()

    root = tk.Tk()
    root.title("WEBM till MP4-konverterare")
    root.geometry("560x220")
    root.resizable(False, False)

    selected_file = tk.StringVar(value="Ingen fil vald")
    status_text = tk.StringVar(value="Välj en .webm-fil för att starta.")

    def choose_file() -> None:
        file_path = filedialog.askopenfilename(
            title="Välj WEBM-fil",
            filetypes=[("WEBM-filer", "*.webm")],
        )
        if file_path:
            selected_file.set(file_path)
            status_text.set("Klar för konvertering.")

    def convert_selected() -> None:
        src_text = selected_file.get()
        if src_text == "Ingen fil vald":
            messagebox.showwarning("Saknar fil", "Välj en WEBM-fil först.")
            return

        source = Path(src_text)
        destination = source.with_suffix(".mp4")

        try:
            out = convert_webm_to_mp4(source=source, output=destination, overwrite=True)
            status_text.set(f"Färdig: {out.name}")
            messagebox.showinfo("Klart", f"Konverterad till:\n{out}")
        except Exception as exc:  # GUI-fångst för användarvänlig återkoppling
            status_text.set("Fel uppstod under konvertering.")
            messagebox.showerror("Fel", str(exc))

    frame = tk.Frame(root, padx=16, pady=16)
    frame.pack(fill="both", expand=True)

    title = tk.Label(frame, text="WEBM till MP4", font=("Arial", 16, "bold"))
    title.pack(anchor="w", pady=(0, 10))

    file_label = tk.Label(frame, textvariable=selected_file, wraplength=520, justify="left")
    file_label.pack(anchor="w", pady=(0, 12))

    btn_row = tk.Frame(frame)
    btn_row.pack(anchor="w", pady=(0, 12))

    choose_btn = tk.Button(btn_row, text="Välj WEBM-fil", command=choose_file)
    choose_btn.pack(side="left", padx=(0, 8))

    convert_btn = tk.Button(btn_row, text="Konvertera till MP4", command=convert_selected)
    convert_btn.pack(side="left")

    status = tk.Label(frame, textvariable=status_text, fg="#444")
    status.pack(anchor="w")

    root.mainloop()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Konvertera WEBM till MP4 med ffmpeg (CLI eller enkelt GUI)."
    )
    parser.add_argument("input", nargs="?", help="Sökväg till input.webm")
    parser.add_argument("-o", "--output", help="Sökväg till output.mp4")
    parser.add_argument("--overwrite", action="store_true", help="Skriv över befintlig output")
    parser.add_argument("--crf", type=int, default=23, help="Kvalitet (standard: 23)")
    parser.add_argument(
        "--preset",
        default="medium",
        choices=[
            "ultrafast",
            "superfast",
            "veryfast",
            "faster",
            "fast",
            "medium",
            "slow",
            "slower",
            "veryslow",
        ],
        help="x264 preset (standard: medium)",
    )
    parser.add_argument(
        "--gui", action="store_true", help="Starta grafiskt gränssnitt istället för CLI"
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.gui:
        run_gui()
        return

    if not args.input:
        print("Ange en inputfil eller använd --gui. Exempel: python webm_to_mp4_converter.py video.webm")
        sys.exit(2)

    source = Path(args.input)
    output = Path(args.output) if args.output else None

    try:
        out = convert_webm_to_mp4(
            source=source,
            output=output,
            overwrite=args.overwrite,
            crf=args.crf,
            preset=args.preset,
        )
        print(f"Klart: {out}")
    except Exception as exc:
        print(f"Fel: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
