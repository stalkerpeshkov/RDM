# Сторонние компоненты

RDM — самостоятельная оболочка. В портативной сборке отдельными исполняемыми файлами используются неизменённые сторонние программы; RDM не линкуется с их библиотеками. Их лицензии сохраняются.

| Компонент | Версия | Лицензия и исходный код |
|---|---|---|
| yt-dlp | 2026.12.12 (Windows standalone) | [Релиз, исходники и лицензии](https://github.com/yt-dlp/yt-dlp/releases/tag/2026.12.12); Windows-сборка содержит компоненты под GPL-3.0-or-later, см. [раздел лицензий](https://github.com/yt-dlp/yt-dlp/tree/2026.12.12#licensing) |
| FFmpeg / FFprobe | N-125365-g9a01c1cb6a-20260630, win64 GPL | [Точный исходный код FFmpeg](https://github.com/FFmpeg/FFmpeg/tree/9a01c1cb6a4cf87529fe9898b66ec55c5b032639), [исходники сценариев сборки, патчей и сторонних библиотек](https://github.com/yt-dlp/FFmpeg-Builds/tree/autobuild-2026-06-30-16-38), [исходный бинарный релиз](https://github.com/yt-dlp/FFmpeg-Builds/releases/tag/autobuild-2026-06-30-16-38); GPL-3.0-or-later |
| Deno | 2.9.3, x86_64-pc-windows-msvc | [Релиз и исходники](https://github.com/denoland/deno/releases/tag/v2.9.3), MIT и лицензии зависимостей |
| Python | 3.11.9 | [Исходники и лицензия PSF](https://github.com/python/cpython/tree/v3.11.9) |
| Tk / Tcl | В составе Python | [Tcl/Tk](https://www.tcl-lang.org/software/tcltk/) — BSD-подобные лицензии |
| PyInstaller | 5.13.0 | [Исходники и лицензия с исключением для сборок](https://github.com/pyinstaller/pyinstaller/tree/v5.13.0) |

Файлы лицензий исходных проектов находятся в `third-party/`. Исходные коды точных версий и сценарии сборки доступны по ссылкам выше бесплатно. Если ссылки перестанут работать, напишите в Issues репозитория. Инструменты запускаются отдельными процессами. Их исходные версии не модифицированы.

RDM не является официальным продуктом YouTube, Instagram, Reddit, Microsoft или Telegram.
