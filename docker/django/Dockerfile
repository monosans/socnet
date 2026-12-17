# syntax=docker.io/docker/dockerfile:1

FROM docker.io/node:26-trixie-slim AS node-base

WORKDIR /app

COPY --link ./package.json ./

RUN --mount=type=cache,target=/root/.npm,sharing=locked \
  --mount=source=package-lock.json,target=package-lock.json \
  npm ci


FROM node-base AS node-build

RUN --mount=source=tsconfig.json,target=tsconfig.json \
  --mount=source=socnet/static/dom.ts,target=socnet/static/dom.ts \
  --mount=source=socnet/static/private,target=socnet/static/private \
  npm run build


FROM node-base AS node-watch

ARG \
  UID=1000 \
  GID=1000

# UID and GID come from the host and can be anything, 0 and IDs the image uses included.
RUN groupmod --non-unique --gid "${GID}" node \
  && usermod --non-unique --uid "${UID}" node \
  && chown -R "${UID}:${GID}" /home/node

# Docker finds the home by UID, and that may belong to a user of the image.
ENV HOME=/home/node

USER node

CMD ["npm", "run", "watch"]


FROM docker.io/python:3.15-slim-trixie AS python-base

ENV \
  PYTHONDONTWRITEBYTECODE=1 \
  PYTHONUNBUFFERED=1

WORKDIR /app

RUN rm -f /etc/apt/apt.conf.d/docker-clean \
  && echo 'Binary::apt::APT::Keep-Downloaded-Packages "true";' > /etc/apt/apt.conf.d/keep-cache


FROM python-base AS python-builder

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
  --mount=type=cache,target=/var/lib/apt,sharing=locked \
  apt-get update \
  && apt-get install -y --no-install-recommends curl gcc libc6-dev libpq-dev

# The checksum changes with every new beta, so the toolchain layer below is
# rebuilt exactly when there is a new toolchain to install.
ADD --link https://static.rust-lang.org/dist/channel-rust-beta.toml.sha256 /tmp/

RUN curl -sSf 'https://raw.githubusercontent.com/rust-lang/rustup/refs/heads/main/rustup-init.sh' | sh -s -- -y --default-toolchain beta --profile minimal

ENV \
  PATH="/root/.cargo/bin:${PATH}" \
  UV_COMPILE_BYTECODE=1 \
  UV_LINK_MODE=copy \
  UV_PYTHON_DOWNLOADS=0

COPY --link ./socnet_rs/ ./socnet_rs/

ARG EXTRA

RUN --mount=from=ghcr.io/astral-sh/uv,source=/uv,target=/bin/uv \
  --mount=type=cache,target=/app/socnet_rs/target,sharing=locked \
  --mount=type=cache,target=/root/.cache/uv,sharing=locked \
  --mount=type=cache,target=/root/.cargo/registry,sharing=locked \
  --mount=source=pyproject.toml,target=pyproject.toml \
  --mount=source=uv.lock,target=uv.lock \
  uv sync --extra="${EXTRA}" --no-dev --no-install-project --locked


# Profile-guided optimization: an instrumented socnet_rs renders the Rust book
# and the Russian translations and records which code is hot, then it's
# compiled again with that profile.
FROM python-builder AS python-builder-production

ARG EXTRA

RUN rustup component add llvm-tools

ADD --link https://github.com/rust-lang/book.git#c976903459e37407cfa6964530ea3469957b3549:src /tmp/pgo/book

RUN --mount=from=ghcr.io/astral-sh/uv,source=/uv,target=/bin/uv \
  --mount=type=cache,target=/app/socnet_rs/target,sharing=locked \
  --mount=type=cache,target=/root/.cache/uv,sharing=locked \
  --mount=type=cache,target=/root/.cargo/registry,sharing=locked \
  --mount=source=pyproject.toml,target=pyproject.toml \
  --mount=source=uv.lock,target=uv.lock \
  --mount=source=docker/django/pgo_train.py,target=/tmp/pgo_train.py \
  --mount=source=locale/ru/LC_MESSAGES/django.po,target=/tmp/django.po \
  build() { \
    RUSTFLAGS="$1" uv sync --extra="${EXTRA}" --no-dev --no-install-project --locked --reinstall-package socnet-rs; \
  } \
  && build -Cprofile-generate=/tmp/pgo/raw \
  && .venv/bin/python /tmp/pgo_train.py /tmp/pgo/book /tmp/django.po \
  && "$(rustc --print sysroot)"/lib/rustlib/*/bin/llvm-profdata merge --output /tmp/pgo/socnet_rs.profdata /tmp/pgo/raw \
  && build -Cprofile-use=/tmp/pgo/socnet_rs.profdata


FROM python-base AS python-ci

ENV DJANGO_SETTINGS_MODULE=config.settings.test

RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
  --mount=type=cache,target=/var/lib/apt,sharing=locked \
  apt-get update \
  && apt-get install -y --no-install-recommends gettext wait-for-it

COPY --from=python-builder --link /app/.venv /app/.venv

ENV PATH="/app/.venv/bin:$PATH"

ENTRYPOINT ["bash", "/app/docker/django/entrypoint.sh"]

CMD ["bash", "/app/docker/django/start.sh"]


FROM python-base AS python-local

ENV DJANGO_SETTINGS_MODULE=config.settings.local

RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
  --mount=type=cache,target=/var/lib/apt,sharing=locked \
  apt-get update \
  && apt-get install -y --no-install-recommends gettext wait-for-it

ARG \
  UID=1000 \
  GID=1000

# UID and GID come from the host and can be anything, 0 and IDs the image uses included.
RUN groupadd --non-unique --gid "${GID}" django \
  && useradd --gid "${GID}" --no-log-init --non-unique --uid "${UID}" django

COPY --from=python-builder --chown=${UID}:${GID} --link /app/.venv /app/.venv

ENV PATH="/app/.venv/bin:$PATH"

USER django

ENTRYPOINT ["bash", "/app/docker/django/entrypoint.sh"]

CMD ["bash", "/app/docker/django/start.sh"]


FROM python-base AS python-production

ENV DJANGO_SETTINGS_MODULE=config.settings.production

RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
  --mount=type=cache,target=/var/lib/apt,sharing=locked \
  apt-get update \
  && apt-get install -y --no-install-recommends gettext libpq5 wait-for-it \
  && groupadd --gid 1000 django \
  && useradd --gid 1000 --no-log-init --uid 1000 django \
  && mkdir -p /var/www/django/static /var/www/django/media \
  && chown 1000:1000 /var/www/django/static /var/www/django/media

COPY --from=python-builder-production --chown=1000:1000 --link /app/.venv /app/.venv
COPY --from=node-build --chown=1000:1000 --link /app/socnet/static/public/ /app/socnet/static/public/

ENV PATH="/app/.venv/bin:$PATH"

COPY --chown=1000:1000 --link . .

RUN chmod +x ./docker/django/*.sh \
  && sed -i 's/\r$//' ./docker/django/*.sh

USER django

ENTRYPOINT ["bash", "/app/docker/django/entrypoint.prod.sh"]

CMD ["bash", "/app/docker/django/start.prod.sh"]
