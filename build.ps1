$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
python -m unittest -v test_core test_integration test_retry test_e2e test_unicode
if ($LASTEXITCODE -ne 0) { throw 'Unit tests failed' }
python -m PyInstaller --onefile --windowed --noconfirm --name RDM-0.2.0 --icon rin.ico --add-data 'rin.ico;.' --add-data 'third-party;third-party' --add-data 'THIRD_PARTY.md;.' --add-binary 'tools\yt-dlp.exe;tools' --add-binary 'tools\ffmpeg.exe;tools' --add-binary 'tools\ffprobe.exe;tools' --add-binary 'tools\deno.exe;tools' rin_download.py
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
