# Сборка и тестирование

Требуется Windows x64, Python 3.11.9 с Tkinter, PyInstaller 5.13.0, Node.js для тестов дополнения. 
Выполните `python -m pip install pyinstaller==5.13.0`.

Создайте папку `tools` и поместите в неё:
- `yt-dlp.exe` из [yt-dlp 2026.12.12](https://github.com/yt-dlp/yt-dlp/releases/tag/2026.12.12);
- `ffmpeg.exe`, `ffprobe.exe` из [win64-gpl FFmpeg N-125365](https://github.com/yt-dlp/FFmpeg-Builds/releases/tag/autobuild-2026-06-30-16-38);
- `deno.exe` из [Deno 2.9.3 Windows x64](https://github.com/denoland/deno/releases/tag/v2.9.3).

Запустите PowerShell из корня репозитория:
```powershell
node .\edge-reddit\test-resolver.js
.\build.ps1
```

Готовый файл: `dist\RDM-0.2.0.exe`. Для проверки комплектации: `dist\RDM-0.2.0.exe --self-test`. Локальные автоматические тесты создают синтетическое видео и проверяют очередь, восстановление после ошибки, звук, MP4, кириллические имена и вставку ссылки. Никакие ролики из внешних источников для этих тестов не используются.

Дополнение: упакуйте содержимое `edge-reddit` в ZIP так, чтобы manifest.json находился в корне архива.
