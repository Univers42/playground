# Every tool the Makefile needs, for a machine where installing them fails. Used by: make docker
# ponytail: base images are pinned by tag, not by digest (the lesson of issue #14); pin digests for byte-identical images.
FROM node:22-bookworm-slim AS node

FROM python:3.12-slim-bookworm
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx \
 && apt-get update \
 && apt-get install -y --no-install-recommends git make openjdk-17-jre-headless \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir pipx==1.7.1
WORKDIR /work

# Downloads go in their own layers, so they happen again only when what they depend on changes.
COPY Makefile ./
COPY .github/workflows/pages.yml .github/workflows/
RUN make node_modules/vite/package.json vendor/markdown-engine
COPY scripts/readme_gate.py scripts/
COPY .github/readme-gate.toml .github/.markdownlint-cli2.jsonc .github/
RUN pipx run --python python3.12 scripts/readme_gate.py --self-test
COPY scripts/conventions.py scripts/
RUN npx --yes "$(grep -o '@commitlint/cli@[0-9.]*' scripts/conventions.py)" --version

COPY . .
EXPOSE 8000
CMD ["make", "serve", "HOST=0.0.0.0"]
