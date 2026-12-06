FROM kicad/kicad:10.0.8@sha256:3f4a01786dfbe803a65f345c3342b765db9add913f5e9448f8356793714ddc34
USER root

# Install the CLI matching the librsvg already in the pinned KiCad image.
RUN sed -i 's|^URIs: http:|URIs: https:|' /etc/apt/sources.list.d/debian.sources \
    && apt-get update \
    && apt-get install -y --no-install-recommends librsvg2-bin=2.60.0+dfsg-1+deb13u1 python3-venv \
    && rm -rf /var/lib/apt/lists/*

COPY cam-requirements.txt /tmp/cam-requirements.txt
RUN python3 -m venv --system-site-packages /opt/coupon-cam \
    && /opt/coupon-cam/bin/pip install --no-cache-dir --only-binary=:all: --no-deps -r /tmp/cam-requirements.txt
ENV PATH="/opt/coupon-cam/bin:${PATH}"
