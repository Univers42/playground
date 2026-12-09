# One command per task, the same on every machine. `make help` lists them.
# The engine commit and the Vite version are read from pages.yml, so a local build matches CI.

PORT ?= 8000
HOST ?= 127.0.0.1
PAGES := .github/workflows/pages.yml
ENGINE_REF := $(shell sed -n '/Univers42\/markdown-engine$$/,/ref:/s/^ *ref: *//p' $(PAGES))
VITE := $(shell grep -o 'vite@[0-9][0-9.]*' $(PAGES) | head -n 1)
GATE := pipx run --python python3.12 scripts/readme_gate.py
IMAGE := playground-dev
DOCKER_HINT := make docker$(if $(MAKECMDGOALS),-$(firstword $(MAKECMDGOALS)))

# $(call need,tool,what it does here,where to get it): stop with the fix, not with a stack trace.
need = command -v $(1) >/dev/null 2>&1 || { printf '✖ %s is missing: it %s.\n  Install it: %s\n  Or run the same command in Docker: %s\n' '$(1)' '$(2)' '$(3)' '$(DOCKER_HINT)'; exit 2; }
# $(call step,title,command): run one check, then say what to do next. Sets fail=1 when it does not pass.
step = printf '\n▶ %s\n' '$(1)'; $(2); case $$? in \
	0) echo '✔ $(1)';; \
	1) echo '✖ $(1): fix what is listed above, then run make $@ again'; fail=1;; \
	*) echo '⚠ $(1) could not run, which says nothing about your work. Read the lines above, or try $(DOCKER_HINT)'; fail=1;; esac

.DEFAULT_GOAL := serve
.PHONY: serve build check test docker clean help hooks need-node

serve: build hooks ## Build the site and serve it on http://localhost:8000 (what plain `make` does)
	@$(call need,python3,serves the site,https://www.python.org/downloads/)
	@echo "▶ Open http://localhost:$(PORT) in your browser. Ctrl+C stops the server; another port: make PORT=8001"
	@python3 -m http.server $(PORT) --bind $(HOST) --directory dist

build: need-node node_modules/vite/package.json vendor/markdown-engine ## Build dist/index.html from napoleon.omd
	@[ "$$(git -C vendor/markdown-engine rev-parse HEAD 2>/dev/null)" = "$(ENGINE_REF)" ] || echo "⚠ vendor/markdown-engine is not at $(ENGINE_REF), the commit CI builds with"
	@node scripts/build.mjs

check: build hooks ## Run the checks of a pull request: build, README gate, branch name and commits
	@$(call need,java,runs LanguageTool for the README gate,Java 17 or later from https://adoptium.net)
	@$(call need,python3.12,runs the README gate,Python 3.12 from https://www.python.org/downloads/)
	@$(call need,pipx,runs the README gate,python3 -m pip install --user pipx)
	@fail=0; \
	$(call step,README gate,$(GATE) README.md); \
	$(call step,Branch and commits,python3 scripts/conventions.py --local); \
	exit $$fail

test: need-node ## Self-test the checks and the game, after changing scripts/
	@$(call need,java,runs LanguageTool for the README gate,Java 17 or later from https://adoptium.net)
	@$(call need,python3.12,runs the README gate,Python 3.12 from https://www.python.org/downloads/)
	@$(call need,pipx,runs the README gate,python3 -m pip install --user pipx)
	@fail=0; \
	$(call step,README gate self-test,$(GATE) --self-test); \
	$(call step,Conventions self-test,python3 scripts/conventions.py --self-test); \
	$(call step,Game self-test,python3 scripts/game.py --self-test); \
	exit $$fail

docker: docker-serve ## The same commands in Docker, when a tool is missing: make docker, make docker-check

# make docker-<command> builds the image (cached after the first time) and runs make <command> inside it.
docker-%:
	@$(call need,docker,runs the commands in a container,https://docs.docker.com/get-docker/)
	docker build -t $(IMAGE) .
	docker run --rm --init $$([ -t 0 ] && echo -it) $(if $(filter serve,$*),-p 127.0.0.1:$(PORT):$(PORT)) \
		$(IMAGE) make $* HOST=0.0.0.0 PORT=$(PORT)

clean: ## Delete what make generated: dist/, node_modules/ and .vite/ (vendor/ is left alone)
	rm -rf dist node_modules .vite

help: ## List these commands
	@awk -F ':.*## ' '/^[a-z]+:.*## /{printf "  make %-7s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

# Commit messages are checked as you commit, by the same rules as CI (.githooks/commit-msg).
hooks:
	@[ "$$(git config core.hooksPath)" = .githooks ] || { git config core.hooksPath .githooks 2>/dev/null \
		&& echo "✔ From now on, git checks each commit message as you write it (.githooks/commit-msg)"; } || true

need-node:
	@$(call need,node,builds the site,Node.js 22 from https://nodejs.org)
	@node -e 'const [a, b] = process.versions.node.split(".").map(Number); process.exit(a > 22 || (a === 22 && b >= 12) || (a === 20 && b >= 19) ? 0 : 1)' \
		|| { echo "✖ Node.js $$(node -v) is too old for Vite 7: install Node.js 22 from https://nodejs.org, or run $(DOCKER_HINT)"; exit 2; }

# Once a lockfile is committed (issue #15), npm ci installs exactly what it records.
node_modules/vite/package.json:
	@echo "▶ Installing $(VITE), once"
	@if [ -f package-lock.json ]; then npm ci; else npm install --prefix . --no-save --no-package-lock --no-audit --no-fund $(VITE); fi

# Cloned only when missing: a vendor/markdown-engine you already have, at any commit, is never touched.
vendor/markdown-engine:
	@$(call need,git,downloads the Markdown engine,https://git-scm.com/downloads)
	@[ -n "$(ENGINE_REF)" ] || { echo "✖ $(PAGES) no longer names the engine commit"; exit 2; }
	@echo "▶ Downloading the Markdown engine at $(ENGINE_REF), once"
	@rm -rf $@.tmp && git clone --quiet --filter=blob:none https://github.com/Univers42/markdown-engine.git $@.tmp \
		&& git -C $@.tmp checkout --quiet $(ENGINE_REF) && mv $@.tmp $@
