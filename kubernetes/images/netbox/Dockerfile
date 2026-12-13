ARG NETBOX_IMAGE=ghcr.io/netbox-community/netbox:v4.7.7@sha256:7d19f1abc91d3819b110b387a6610614274d90bfa106ef33c9f30ec46e52bb43
FROM ${NETBOX_IMAGE}

RUN apt-get update && \
    apt-get install -y --only-upgrade --no-install-recommends libc6 libc-bin libc-gconv-modules-extra && \
    rm -rf /var/lib/apt/lists/*

COPY required-plugins.txt /tmp/required-plugins.txt
COPY verify_plugins.py /tmp/verify_plugins.py
COPY plugins.py /etc/netbox/config/plugins.py

RUN set -eux; \
    uv pip freeze --python /opt/netbox/venv/bin/python > /tmp/base-constraints.txt; \
    uv pip install --python /opt/netbox/venv/bin/python --no-cache \
      --constraint /tmp/base-constraints.txt -r /tmp/required-plugins.txt; \
    DEBUG=true \
      SECRET_KEY=dummyKeyWithMinimumLength------------------------- \
      /opt/netbox/venv/bin/python /opt/netbox/netbox/manage.py collectstatic --no-input; \
    test -s /opt/netbox/netbox/static/netbox_topology_views/css/app.css; \
    test -s /opt/netbox/netbox/static/netbox_topology_views/js/app.js; \
    /opt/netbox/venv/bin/python /tmp/verify_plugins.py /tmp/required-plugins.txt; \
    rm /tmp/required-plugins.txt /tmp/base-constraints.txt /tmp/verify_plugins.py
