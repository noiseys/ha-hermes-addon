# Official image, pinned by digest. Renovate bumps it.
FROM nousresearch/hermes-agent:v1.0.7@sha256:23c880e74ba785f7a6a39455a712bf2a1d4c798d63aa29034919a1464383c68f

# nginx as an extra s6 service (see rootfs/), in front of the loopback-only dashboard.
RUN apt-get update \
    && apt-get install -y --no-install-recommends nginx linux-libc-dev \
    && dpkg --compare-versions "$(dpkg-query -W -f='${Version}' linux-libc-dev)" ge 6.12.122-1 \
    && rm -rf /var/lib/apt/lists/*

# Vite's preload helper hardcodes base "/", so lazy chunks (Chat, xterm)
# miss the ingress prefix. Prefix it at runtime; build fails if upstream changes it.
# Drop once Hermes builds with a runtime base.
RUN cd /opt/hermes/hermes_cli/web_dist/assets \
    && f=$(grep -l 'function(e){return`/`+e}' *.js) \
    && sed -i 's#function(e){return`/`+e}#function(e){return(window.__HERMES_BASE_PATH__||``)+`/`+e}#' $f

# Guard the v1.0.6 dashboard script before wrapping it. Load private values
# after with-contenv, then bypass the original shebang before its UID drop.
RUN cd /etc/s6-overlay/s6-rc.d/dashboard \
    && echo '7d61aa0261d20126794c9b51761a05021ce24ee2966b481967cfb19502c4f269  run' | sha256sum -c - \
    && mv run run.upstream \
    && printf '%s\n' '#!/command/with-contenv /bin/sh' \
        'exec /command/s6-envdir -f -n /run/ha-dashboard-env /bin/sh /etc/s6-overlay/s6-rc.d/dashboard/run.upstream "$@"' > run \
    && chmod 0755 run

# nginx service + config.
COPY rootfs /

# The dashboard listens on loopback only, on port 9120. nginx sits in front of it:
# - port 8099 is the sidebar (ingress). Home Assistant already checks the user there.
# - port 9119 is the published port, for remote access.
# On loopback, Hermes asks for no login. Once HERMES_DASHBOARD_PUBLIC_URL is set
# (see cont-init.d/016-direct-access), it asks for its login on every request.
ENV HERMES_DASHBOARD=1 \
    HERMES_DASHBOARD_HOST=127.0.0.1 \
    HERMES_DASHBOARD_PORT=9120

# Gateway stays up even with no platform configured.
CMD ["gateway", "run"]
