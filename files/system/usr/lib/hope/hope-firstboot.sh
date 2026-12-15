#!/bin/sh
# İlk açılışta (ve Brave silinirse) Brave'i Flathub'dan kurar. İnternet yoksa sonraki açılışta tekrar dener.
flatpak info --system com.brave.Browser >/dev/null 2>&1 && exit 0
flatpak remote-add --system --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
exec flatpak install --system -y --noninteractive flathub com.brave.Browser
