[app]
title = Knife Hit
package.name = knifehit
package.domain = org.knifehit
source.dir = .
source.include_exts = py,json,wav,png,ttf
source.exclude_dirs = tests, tools, saves, bin, .github, .buildozer, .venv, __pycache__
source.exclude_patterns = *.bat,README.md,.gitignore
version = 1.0.0

# Версии как в рабочей сборке NEXUS: закреплённый p4a + NDK 25b.
# В этом p4a: Python 3.11.5, рецепт pygame 2.1.0, Cython 0.29.36.
requirements = python3,pygame,sdl2,sdl2_image,sdl2_mixer,sdl2_ttf,setuptools

orientation = portrait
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
