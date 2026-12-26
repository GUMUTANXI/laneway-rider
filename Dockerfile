FROM python:3.12-slim-bookworm
ENV PYTHONPATH=/opt/laneway PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN --mount=type=bind,source=.,target=/source,ro \
    --mount=type=secret,id=ca_bundle,required=false \
    set -e; if test -r /run/secrets/ca_bundle; then export PIP_CERT=/run/secrets/ca_bundle; fi; \
    pip install --only-binary=:all: --require-hashes -r /source/requirements.txt && pip check && \
    mkdir -p /opt/laneway && cd /opt/laneway && cp -R /source/app /source/tests . && cp -R /source/ui/dist ./static && \
    chmod -R a+rX,go-w /opt/laneway

USER 10001:10001
EXPOSE 8080
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8080","--no-access-log","--no-server-header"]
