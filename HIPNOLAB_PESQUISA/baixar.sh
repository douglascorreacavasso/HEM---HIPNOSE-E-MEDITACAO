#!/bin/bash
# baixa legenda (pt) + 3 min de audio (de 4:00 a 7:00) de cada video da pesquisa
cd "/e/HIPNOLAB_PESQUISA/videos"
YT="/c/Users/Douglas/Downloads/ARCH-NEURAL 3D-MNLS v3/.venv/Scripts/yt-dlp.exe"
FF=$("/d/PROGRAMAS/MY_AI/02_MODELOS_MOTORES_E_GERACAO/AutoHipnose/AutoHipnose/.venv/Scripts/python.exe" -c "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())")
for id in KtqcmmG5CSY 5wWxOaNBYMY aVBQNDHRcqk oYsAooePQx8 BuJrjn5or4k Gf_PdXNP-eg FOBOa-AIFMg b4Z9DCY_Q7M n6ii-mMBI1c qXbHkdb3FnI NnXXVsHe39A yqNELZ9UUpU zlok4D2M22o U7GqtGgEjDM 3QTdc9zT0Cw HxWl_h-DHZg IuKkTZW-hns 61TzKyzHuYw nsLL6rF79BI; do
  if ! ls "$id".pt*.vtt >/dev/null 2>&1; then
    "$YT" --skip-download --write-auto-subs --write-subs --sub-langs "pt" --sub-format vtt -o "%(id)s.%(ext)s" "https://www.youtube.com/watch?v=$id" 2>&1 | grep -E "Destination|ERROR" | head -2
    sleep 45
  fi
  if ! ls "$id".m4a "$id".webm "$id".opus >/dev/null 2>&1; then
    "$YT" -f "bestaudio[ext=m4a]/bestaudio" --download-sections "*240-420" --ffmpeg-location "$FF" -o "%(id)s.%(ext)s" "https://www.youtube.com/watch?v=$id" 2>&1 | grep -E "Destination|ERROR" | head -2
    sleep 45
  fi
done
ls -la; du -sh .
