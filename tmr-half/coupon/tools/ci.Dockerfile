FROM kicad/kicad:10.0.8@sha256:3f4a01786dfbe803a65f345c3342b765db9add913f5e9448f8356793714ddc34
USER root

# Freeze the signed solver inputs, including transitive dependencies.
RUN sed -i -E 's|^URIs: https?://deb.debian.org/(debian[^ ]*)|URIs: https://snapshot.debian.org/archive/\1/20261205T120000Z|; s|^Signed-By:|Check-Valid-Until: no\nSigned-By:|' /etc/apt/sources.list.d/debian.sources \
    && apt-get -o Acquire::Retries=3 update \
    && apt-get install -y --no-install-recommends \
        librsvg2-bin=2.60.0+dfsg-1+deb13u1 python3-venv=3.13.5-1 python3.13-venv=3.13.5-2+deb13u5 \
        python3-pip-whl=25.1.1+dfsg-1 python3-setuptools-whl=78.1.1-0.1 \
    && rm -rf /var/lib/apt/lists/*

COPY cam-requirements.txt /tmp/cam-requirements.txt
RUN python3 -m venv --system-site-packages /opt/coupon-cam \
    && /opt/coupon-cam/bin/pip install --no-cache-dir --only-binary=:all: --no-deps --require-hashes -r /tmp/cam-requirements.txt
ENV PATH="/opt/coupon-cam/bin:${PATH}"
