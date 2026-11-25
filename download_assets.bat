pyrh@echo off
REM Run this ONCE from the EduLearn folder, while connected to the internet.
echo Downloading Bootstrap...
mkdir static\vendor\bootstrap 2>nul
mkdir static\fonts 2>nul
curl -fL -o static\vendor\bootstrap\bootstrap.min.css https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css
curl -fL -o static\vendor\bootstrap\bootstrap.rtl.min.css https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.rtl.min.css
curl -fL -o static\vendor\bootstrap\bootstrap.bundle.min.js https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js
echo Downloading fonts...
for %%w in (400 500 600 700) do curl -fL -o static\fonts\public-sans-latin-%%w-normal.woff2 https://cdn.jsdelivr.net/npm/@fontsource/public-sans/files/public-sans-latin-%%w-normal.woff2
for %%w in (500 600) do curl -fL -o static\fonts\fraunces-latin-%%w-normal.woff2 https://cdn.jsdelivr.net/npm/@fontsource/fraunces/files/fraunces-latin-%%w-normal.woff2
for %%w in (400 600 700) do curl -fL -o static\fonts\cairo-arabic-%%w-normal.woff2 https://cdn.jsdelivr.net/npm/@fontsource/cairo/files/cairo-arabic-%%w-normal.woff2
echo.
echo Done. Check that static\vendor\bootstrap contains 3 files and static\fonts contains 9 files.
pause
