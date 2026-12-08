[app]
title = Wolfenstein 3
package.name = wolfenstein3
package.domain = org.retro
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,wav,mp3,ogg
source.exclude_dirs = tests,bin,backup,scrapped,.kivy,.github
version = 1.0
requirements = python3==3.11.6,kivy==2.3.0,sdl2_mixer
orientation = landscape
fullscreen = 1
android.archs = arm64-v8a
android.build_tools = 34.0.0
android.accept_sdk_license = True
icon.filename = %(source.dir)s/icon.png

[buildozer]
log_level = 2
warn_on_root = 0
