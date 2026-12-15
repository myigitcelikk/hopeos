# HopeOS — yerel derleme (podman build). Bazzite üstüne Hope katmanı.
# NVIDIA için: --build-arg BASE=ghcr.io/ublue-os/bazzite-nvidia:stable
ARG BASE=ghcr.io/ublue-os/bazzite:stable
FROM ${BASE}

COPY files/system/ /

RUN chmod 0755 /usr/lib/hope/hoped.py /usr/bin/hope-open /usr/lib/hope/hope-firstboot.sh && \
    systemctl enable hoped.service systemd-resolved.service hope-firstboot.service && \
    fc-cache -f /usr/share/fonts/hope && \
    (gtk-update-icon-cache -f /usr/share/icons/hicolor || true) && \
    ostree container commit

LABEL org.opencontainers.image.title="HopeOS" \
      org.opencontainers.image.description="Hope sistemi gömülü, oyun dostu Linux (Bazzite tabanlı)"
