ARG DOCKTINEL_IMAGE=ghcr.io/xtrime-ru/docktinel:0.3.1

FROM ${DOCKTINEL_IMAGE} AS docktinel

FROM ubuntu:24.04 AS runtime

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl dnsutils gettext-base \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /
COPY --from=coredns/coredns:1.15.0 /coredns /coredns

COPY Corefile.template config.sh /root/

ENTRYPOINT []
CMD []

COPY --from=docktinel /usr/local/bin/docktinel /usr/local/bin/docktinel
COPY --from=xtrime/antizapret-vpn:6.12.6 --chmod=0755 /usr/local/lib/docktinel/ /usr/local/lib/docktinel/
COPY --chmod=0755 docktinel.sh /etc/docktinel/tasks.sh
HEALTHCHECK NONE
