# HopeOS — Aurora (Universal Blue, Fedora Atomic + KDE Plasma) üstüne Hope katmanı.
# Yerelde: podman build -t hopeos .
# NVIDIA kartsız makine için: --build-arg BASE=ghcr.io/ublue-os/aurora:stable
# Hedef bilgisayarda NVIDIA RTX 4060 var: NVIDIA sürücülü (açık çekirdek modülü) Aurora
ARG BASE=ghcr.io/ublue-os/aurora-nvidia-open:stable
FROM ${BASE}

COPY files/system/ /

# Universal Blue şablonundaki gibi: önbellek ve geçici klasörler imaja girmesin
RUN --mount=type=bind,source=build,target=/ctx \
    --mount=type=cache,dst=/var/cache \
    --mount=type=cache,dst=/var/log \
    --mount=type=tmpfs,dst=/tmp \
    set -eux && \
    chmod 0755 /usr/lib/hope/hoped.py /usr/bin/hope-open /usr/lib/hope/hope-firstboot.sh && \
    bash /ctx/kimlik.sh && \
    systemctl enable hoped.service hope-app.service systemd-resolved.service hope-firstboot.service && \
    fc-cache -f /usr/share/fonts/hope && \
    (gtk-update-icon-cache -f /usr/share/icons/hicolor || true)

# bootc'un kendi kontrolü: imaj kurulabilir/önyüklenebilir durumda mı
RUN bootc container lint

LABEL org.opencontainers.image.title="HopeOS" \
      org.opencontainers.image.description="Hope sistemi gömülü Linux (Aurora tabanlı)" \
      org.opencontainers.image.source="https://github.com/myigitcelikk/hopeos"
