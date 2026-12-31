[app]
title = TRACE
package.name = traceforensics
package.domain = com.sky.trace
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf,json
source.exclude_dirs = tests,bin,.buildozer,.git,.github
version = 1.0.0

requirements = python3,kivy==2.3.0,kivymd==1.2.0,pyjnius,android,plyer,reportlab,sqlite3,openssl,arabic-reshaper,python-bidi,pillow

orientation = portrait
fullscreen = 0

android.api = 34
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a,armeabi-v7a
android.allow_backup = False
android.enable_androidx = True
android.accept_sdk_license = True

# Privacy-first minimal permissions: NO INTERNET permission requested
android.permissions = READ_MEDIA_IMAGES,READ_MEDIA_VIDEO,READ_MEDIA_AUDIO,READ_EXTERNAL_STORAGE

[buildozer]
log_level = 2
warn_on_root = 1
