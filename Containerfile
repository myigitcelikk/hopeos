# HopeOS — Aurora (Universal Blue, Fedora Atomic + KDE Plasma) üstüne Hope katmanı.
# Yerelde: podman build -t hopeos .
# NVIDIA'lı makine için: --build-arg BASE=ghcr.io/ublue-os/aurora-nvidia-open:stable
ARG BASE=ghcr.io/ublue-os/aurora:stable
FROM ${BASE}

COPY files/system/ /
COPY build/kimlik.sh /tmp/kimlik.sh

RUN chmod 0755 /usr/lib/hope/hoped.py /usr/bin/hope-open /usr/lib/hope/hope-firstboot.sh && \
    bash /tmp/kimlik.sh && rm -f /tmp/kimlik.sh && \
    systemctl enable hoped.service systemd-resolved.service hope-firstboot.service && \
    fc-cache -f /usr/share/fonts/hope && \
    (gtk-update-icon-cache -f /usr/share/icons/hicolor || true) && \
    ostree container commit

LABEL org.opencontainers.image.title="HopeOS" \
      org.opencontainers.image.description="Hope sistemi gömülü Linux (Aurora tabanlı)" \
      org.opencontainers.image.source="https://github.com/myigitcelikk/hopeos"
