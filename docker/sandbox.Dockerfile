# Yuxi 轻量沙盒镜像：单租户、非 root、按 Run 用完即弃。
FROM node:24-slim AS node-runtime

FROM python:3.13-slim

ENV DEBIAN_FRONTEND=noninteractive \
    TZ=Asia/Shanghai \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        bash \
        ca-certificates \
        curl \
        file \
        fonts-wqy-zenhei \
        fonts-wqy-microhei \
        git \
        iproute2 \
        jq \
        libcap2-bin \
        procps \
        ripgrep \
        unzip \
        util-linux \
    && rm -rf /var/lib/apt/lists/*

# 固定普通用户与现有 Workspace 文件身份一致；/usr/bin/python3 供 runner 的 python 模式使用。
RUN groupadd --gid 1000 user \
    && useradd --uid 1000 --gid 1000 --create-home --shell /bin/bash user \
    && ln -sf /usr/local/bin/python3 /usr/bin/python3 \
    && ln -sf /usr/local/bin/pip3 /usr/bin/pip3 \
    && mkdir -p /home/user/workspace /home/user/skills \
    && chown -R 1000:1000 /home/user

COPY --from=node-runtime /usr/local/bin/node /usr/local/bin/node
COPY --from=node-runtime /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/npm
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx \
    && node --version && npm --version

RUN npm install --global --ignore-scripts skills@1.11.0 && npm cache clean --force

# 索引可覆盖：镜像站缺包时用 --build-arg PIP_INDEX_URL=... 换源，无需改 Dockerfile。
ARG PIP_INDEX_URL=
ARG PIP_TRUSTED_HOST=

RUN pip_args=""; \
    if [ -n "$PIP_INDEX_URL" ]; then pip_args="--index-url $PIP_INDEX_URL"; fi; \
    if [ -n "$PIP_TRUSTED_HOST" ]; then pip_args="$pip_args --trusted-host $PIP_TRUSTED_HOST"; fi; \
    pip install --no-cache-dir --retries 5 --timeout 60 $pip_args \
        beautifulsoup4 \
        httpx \
        openpyxl \
        pillow \
        pymysql \
        requests \
        "matplotlib>=3.10,<3.11" \
        "pandas>=2.2.3,<2.4" \
        "python-docx>=1.1.2,<2" \
        "xlrd>=2.0.1,<3" \
        "xlsxwriter>=3.2,<4"

COPY --from=ghcr.io/astral-sh/uv:0.12.6 /uv /uvx /usr/local/bin/

USER 1000:1000
WORKDIR /home/user
CMD ["sleep", "infinity"]
