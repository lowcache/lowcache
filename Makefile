# LOWCACHE profile: drawing-set sheets (main) + volinit-style HUD revamp.
#
# The sheets in assets/ are build output. Edit scripts/build_sheets.py (layout
# and copy) or scripts/drawset.py (primitives), then `make sheets`.
#
# The revamp panels in assets/hud/ are build output. Edit scripts/build_hud.py
# (scenes) or scripts/hud_core.py (primitives), then `make hud`.

PY_ENV := python3.withPackages(p:[p.fonttools p.brotli])
NIXSH  := nix-shell -p '$(PY_ENV)' --run
PY_HUD_ENV := python3.withPackages(p:[p.pillow p.numpy p.fonttools p.brotli])
NIXSH_HUD  := nix-shell -p '$(PY_HUD_ENV)' --run
HUD_FLAGS ?=
PORT   ?= 8731

.PHONY: sheets avatar stats preview serve hud hud-preview clean help

help:
	@echo 'make sheets       rebuild assets/*.svg from scripts/'
	@echo 'make hud          rebuild assets/hud/*.gif (revamp; HUD_FLAGS="--only boot")'
	@echo 'make avatar       rebuild assets/avatar.svg + .png (profile picture)'
	@echo 'make stats        refresh assets/stats.json from the GitHub API'
	@echo 'make preview      serve the drawing-set preview (PORT=$(PORT))'
	@echo 'make hud-preview  serve the revamp README preview (PORT=$(PORT))'
	@echo 'make clean        drop __pycache__'

# Rebuilds every sheet. Fails loudly if any text overflows its box -- that is
# drawset.fit() doing its job, not a broken build.
sheets:
	$(NIXSH) 'python3 scripts/build_sheets.py'

# Rebuilds the animated HUD panels. GIFs, not animated SVGs: GitHub strips
# SMIL/CSS animation from <img>-embedded SVGs. Pass HUD_FLAGS="--only boot,root"
# (or --fps / --colors) to build a subset or tune the encoder.
hud:
	$(NIXSH_HUD) 'python3 scripts/build_hud.py $(HUD_FLAGS)'

# Emits both: the SVG is source of truth, the PNG is what GitHub accepts for an
# avatar upload (it rejects SVG). Rasterised through librsvg, not ImageMagick's
# internal renderer.
avatar:
	python3 scripts/build_avatar.py

stats:
	python3 scripts/gen-stats.py

# Checks the sheets through the same <img> path GitHub uses. Loading them as
# top-level documents is NOT a valid check: animation and external font loading
# behave differently there. See scripts/preview.html.
preview: serve

serve:
	@echo 'preview -> http://127.0.0.1:$(PORT)/scripts/preview.html'
	@python3 -m http.server $(PORT) --bind 127.0.0.1

# Local mirror of the revamp README (same GIFs, markdown structure and links).
hud-preview:
	@echo 'hud preview -> http://127.0.0.1:$(PORT)/scripts/hud_preview.html'
	@python3 -m http.server $(PORT) --bind 127.0.0.1

clean:
	rm -rf scripts/__pycache__
