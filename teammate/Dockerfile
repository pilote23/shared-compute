# One per teammate's computer: local proxy, Multica daemon, Claude Code and Codex.
# Build from the repository root: docker compose -f teammate/compose.yml build
FROM golang:1.27-trixie AS proxy
WORKDIR /src
COPY proxy/ .
RUN CGO_ENABLED=0 go test ./... && CGO_ENABLED=0 go build -trimpath -o /proxy .

FROM node:22-trixie-slim
ARG TARGETARCH
ARG CLAUDE_CODE_VERSION=2.1.358
ARG CODEX_VERSION=0.180.0
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl git gh openssh-client python3 ripgrep procps \
 && rm -rf /var/lib/apt/lists/* \
 && npm install -g @anthropic-ai/claude-code@$CLAUDE_CODE_VERSION @openai/codex@$CODEX_VERSION && npm cache clean --force
RUN case "$TARGETARCH" in \
      amd64) sum=87cf76bef6fd81dab4434232e4149c97535e53f323e1b1b01d942864ba01b03a ;; \
      arm64) sum=b655a66bcde3de46c3e4a021f4195e8a46aa7daa05ec8efe03fe2f7801d69bee ;; \
      *) echo "unsupported: $TARGETARCH"; exit 1 ;; esac \
 && curl -fsSL -o /tmp/m.tgz https://github.com/multica-ai/multica/releases/download/v0.17.3/multica-cli-0.17.3-linux-$TARGETARCH.tar.gz \
 && echo "$sum  /tmp/m.tgz" | sha256sum -c && tar xzf /tmp/m.tgz -C /usr/local/bin multica && rm /tmp/m.tgz
# Agents run as "agent". The proxy has its own user, so agents cannot read the service token.
RUN userdel -r node && useradd -m -u 1000 -s /bin/bash agent && useradd -r -M -s /usr/sbin/nologin cfproxy
COPY --from=proxy /proxy /usr/local/bin/cf-proxy
COPY teammate/entrypoint.sh /usr/local/bin/entrypoint.sh
ENV MULTICA_SERVER_URL=ws://127.0.0.1:19700/ws DISABLE_AUTOUPDATER=1 DO_NOT_TRACK=1
WORKDIR /home/agent
ENTRYPOINT ["/bin/bash", "/usr/local/bin/entrypoint.sh"]
