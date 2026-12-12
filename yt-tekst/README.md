# yt-tekst

YouTube-lyd til tekst. Laster ned lydsporet med [yt-dlp](https://github.com/yt-dlp/yt-dlp) og transkriberer det lokalt med [faster-whisper](https://github.com/SYSTRAN/faster-whisper). Bruker **ikke** YouTubes egne undertekster (CC), så det virker også på videoer uten undertekster.

## Bruk

```bash
pip install -r requirements.txt
python yt_tekst.py "https://www.youtube.com/watch?v=..." -s no -m small -f srt
```

| Valg | Betydning |
|---|---|
| `-m` | modell: `tiny`, `base`, `small` (standard), `medium`, `large-v3` |
| `-s` | språkkode (`no`, `en`, …); utelatt = automatisk |
| `-f` | `txt` (standard), `srt`, `vtt`, `json` |
| `-o` | utfil |
| `--cookies` | cookies.txt hvis YouTube krever innlogging |
| `--gpu` | bruk CUDA |

Ingen egen ffmpeg-installasjon kreves (faster-whisper dekoder via PyAV). Første kjøring laster ned Whisper-modellen.

## GitHub Actions

Actions → «Transkriber YouTube-video» → Run workflow → lim inn lenke. Resultatet ligger som artefakt `transkripsjon`.
YouTube blokkerer ofte IP-adresser fra datasentre. Feiler nedlastingen med «Sign in to confirm you're not a bot», legg en eksportert `cookies.txt` inn som repo-hemmelighet `YT_COOKIES`.

## Lisens
MIT
