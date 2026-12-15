FROM python:3.13-alpine

ARG BUILD_VERSION
ARG BUILD_ARCH
LABEL io.hass.version="${BUILD_VERSION}" \
      io.hass.type="app" \
      io.hass.arch="${BUILD_ARCH}"

RUN apk add --no-cache ca-certificates && pip install --no-cache-dir PyYAML==6.0.3
COPY app /app
COPY rootfs/ /
WORKDIR /app
EXPOSE 8099
CMD ["python", "-u", "/app/server.py"]
