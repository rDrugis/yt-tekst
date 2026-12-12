#!/usr/bin/env python3
"""yt-tekst: YouTube-lyd -> tekst. Laster ned lydsporet og transkriberer det
lokalt med Whisper (faster-whisper). Bruker IKKE YouTubes undertekster (CC)."""
import argparse
import json
import pathlib
import sys
import tempfile


def tid(sek: float, skilletegn: str) -> str:
    ms = int(round(sek * 1000))
    t, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{t:02d}:{m:02d}:{s:02d}{skilletegn}{ms:03d}"


def last_ned_lyd(url: str, mappe: pathlib.Path, cookies: str | None):
    from yt_dlp import YoutubeDL

    valg = {
        "format": "bestaudio/best",
        "outtmpl": str(mappe / "%(id)s.%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
    }
    if cookies:
        valg["cookiefile"] = cookies
    with YoutubeDL(valg) as ydl:
        info = ydl.extract_info(url, download=True)
        fil = pathlib.Path(ydl.prepare_filename(info))
    return fil, info.get("title") or info.get("id") or "video", info.get("id") or "video"


def transkriber(fil: pathlib.Path, modell: str, sprak: str | None, enhet: str):
    from faster_whisper import WhisperModel

    compute = "float16" if enhet == "cuda" else "int8"
    m = WhisperModel(modell, device=enhet, compute_type=compute)
    deler, info = m.transcribe(str(fil), language=sprak, vad_filter=True)
    print(f"Språk: {info.language} (sikkerhet {info.language_probability:.2f}), "
          f"lengde {info.duration:.0f} s", file=sys.stderr)
    segmenter = []
    for d in deler:
        segmenter.append({"start": d.start, "slutt": d.end, "tekst": d.text.strip()})
        print(f"[{tid(d.start, '.')[:-4]}] {d.text.strip()}", file=sys.stderr)
    return segmenter, info.language


def skriv(segmenter, utfil: pathlib.Path, format: str):
    if format == "txt":
        innhold = "\n".join(s["tekst"] for s in segmenter) + "\n"
    elif format == "srt":
        innhold = "\n".join(
            f"{i}\n{tid(s['start'], ',')} --> {tid(s['slutt'], ',')}\n{s['tekst']}\n"
            for i, s in enumerate(segmenter, 1))
    elif format == "vtt":
        innhold = "WEBVTT\n\n" + "\n".join(
            f"{tid(s['start'], '.')} --> {tid(s['slutt'], '.')}\n{s['tekst']}\n"
            for s in segmenter)
    else:
        innhold = json.dumps(segmenter, ensure_ascii=False, indent=2)
    utfil.write_text(innhold, encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description="YouTube-lyd til tekst (uten CC).")
    p.add_argument("url", help="YouTube-lenke eller lydfil i repoet")
    p.add_argument("-m", "--modell", default="small",
                   help="tiny, base, small, medium, large-v3 (standard: small)")
    p.add_argument("-s", "--sprak", default=None,
                   help="språkkode, f.eks. no, en (standard: automatisk)")
    p.add_argument("-f", "--format", default="txt", choices=["txt", "srt", "vtt", "json"])
    p.add_argument("-o", "--ut", default=None, help="utfil (standard: <tittel>.<format>)")
    p.add_argument("--cookies", default=None, help="cookies.txt hvis YouTube krever innlogging")
    p.add_argument("--gpu", action="store_true", help="bruk CUDA")
    a = p.parse_args()

    lokal = pathlib.Path(a.url)
    if lokal.is_file():
        fil, tittel, vid = lokal, lokal.name, lokal.stem
        print(f"Transkriberer «{tittel}» med {a.modell} ...", file=sys.stderr)
        segmenter, _ = transkriber(fil, a.modell, a.sprak, "cuda" if a.gpu else "cpu")
    else:
        with tempfile.TemporaryDirectory() as tmp:
            print("Laster ned lyd ...", file=sys.stderr)
            fil, tittel, vid = last_ned_lyd(a.url, pathlib.Path(tmp), a.cookies)
            print(f"Transkriberer «{tittel}» med {a.modell} ...", file=sys.stderr)
            segmenter, _ = transkriber(fil, a.modell, a.sprak, "cuda" if a.gpu else "cpu")

    utfil = pathlib.Path(a.ut or f"{vid}.{a.format}")
    skriv(segmenter, utfil, a.format)
    print(f"Ferdig: {utfil}", file=sys.stderr)


if __name__ == "__main__":
    main()
