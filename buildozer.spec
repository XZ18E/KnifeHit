[app]
title = Knife Hit
package.name = knifehit
package.domain = org.knifehit
source.dir = .
source.include_exts = py,json,wav,png,ttf
source.exclude_dirs = tests, tools, saves, bin, .github, .buildozer, .venv, __pycache__
source.exclude_patterns = *.bat,README.md,.gitignore
version = 1.1.0

# Версии как в рабочей сборке NEXUS: закреплённый p4a + NDK 25b.
# Python 3.10: старый pygame 2.1.0 не собирается на 3.11 (longintrepr.h). Cython 0.29.36.
requirements = python3==3.10.12,hostpython3==3.10.12,pygame,sdl2,sdl2_image,sdl2_mixer,sdl2_ttf,setuptools

orientation = portrait

# Иконка, адаптивная иконка (передний план + фон) и нативная заставка до запуска Python
icon.filename = %(source.dir)s/assets/images/icon.png
icon.adaptive_foreground.filename = %(source.dir)s/assets/images/icon_fg.png
icon.adaptive_background.filename = %(source.dir)s/assets/images/icon_bg.png
presplash.filename = %(source.dir)s/assets/images/presplash.png
android.presplash_color = #3A3278
fullscreen = 1
android.api = 33
android.ndk = 25b
android.ndk_api = 24
android.minapi = 24
android.archs = arm64-v8a
android.accept_sdk_license = True
android.allow_backup = True
p4a.branch = v2024.01.21
p4a.bootstrap = sdl2

[buildozer]
log_level = 2
warn_on_root = 1
