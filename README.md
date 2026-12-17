<!--
  github.com/lowcache — revamp/volinit-hud demo branch.

  Every GIF in assets/hud/ is build output. Do not hand-edit them; edit
  scripts/build_hud.py (scenes, copy) or scripts/hud_core.py (primitives) and
  run `make hud`. Preview locally with `make hud-preview`.

  GitHub strips SMIL/CSS animation from <img>-embedded SVGs (verified on the
  earlier animated-terminal attempt), so every animated panel ships as a
  looping GIF. The visual language is volinit's HUD re-skinned to the
  blueprint palette: deep paper ground, ink-white text, blueprint-blue accent,
  pink redline highlights, 5x7 dot-matrix wordmark, wireframe meshes, thin HUD
  frames and barcodes.

  No markdown headings on purpose: the panels carry their own typography, and
  GitHub's h1/h2 styling would cut across it. No external images or badges
  either, so nothing here can break when someone else's service goes down.
-->

<div align="center">

<img src="assets/hud/boot.gif" width="100%" alt="Boot sequence. A 5 by 7 dot-matrix LOWCACHE wordmark assembles left to right from ember and bone pixels on obsidian, with the line LOWCACHE / ADMIN typed above and a pulsing [ PRESS ANY KEY ] prompt below, then dissolves and loops.">

<img src="assets/hud/root.gif" width="100%" alt="Admin panel root. Four framed category tiles hold rotating wireframes — globe, nested cubes, icosphere, hyperboloid. Selection sweeps through 01 IDENTITY, 02 REPOS, 03 SURVEY and 04 LINKS, with a typed detail line for each: lowcache, self-taught, 15+ years on Linux, freelance; five source repositories; 15 source repos, 30 stars, 6 languages, on GitHub since 2022; and profile links.">

<img src="assets/hud/identity.gif" width="100%" alt="Identity panel, sheet ADM-02. An exploded wireframe stack of five layers rotates while its parts list highlights each in turn: 01 Agents, 02 Nix, 03 tmpfs root, 04 /persist, 05 Hardware. The volatile tmpfs root layer is marked in crimson above a datum line reading VOLATILE ABOVE — RE-DERIVED EVERY BOOT. Header data: handle lowcache, sponsor accepting offers, status freelance · available, certs a+ linux+. Notes describe a self-taught Linux freelancer with a NixOS workstation whose root filesystem lives in RAM and is destroyed on every boot; everything durable is mapped by name, everything else re-derived from a flake.">

<img src="assets/hud/repos.gif" width="100%" alt="Repository index, sheet ADM-03. A wireframe viewport crossfades between rotating shapes for five repositories while the list cycles the selection: LC-101 volnixos, a NixOS workstation with a tmpfs root; LC-102 mcp-box, isolated Linux containers for MCP servers; LC-103 memd, project memory for coding agents; LC-104 rubberbandbox, applied physics within an Agent Security Sandbox; LC-105 noctalia-claude-plugin, a Claude Code plugin for the Noctalia desktop shell. A note on tooling says generative AI is in the loop, judgement is held by the author, and nothing ships unless it can be explained line by line.">

</div>

<p align="center">
  <a href="https://github.com/lowcache/volnixos">volnixos</a> ·
  <a href="https://github.com/lowcache/volinit">volinit</a> ·
  <a href="https://github.com/lowcache/mcp-box">mcp-box</a> ·
  <a href="https://github.com/lowcache/memd">memd</a> ·
  <a href="https://github.com/lowcache/rubberbandbox">rubberbandbox</a> ·
  <a href="https://github.com/lowcache/noctalia-claude-plugin">noctalia-claude-plugin</a>
</p>

<div align="center">

<img src="assets/hud/survey.gif" width="100%" alt="Survey, sheet ADM-04. Metric tiles count up to 15 source repositories, 30 stars, 6 languages, and on GitHub since 2022. Animated bars show language distribution by weight across all public repositories: Python 48.7%, Nix 17.5%, Luau 7.3%, Shell 5.0%, HTML 4.4%, Rust 3.9%. A wireframe icosphere with a radar sweep sits beside the bars.">

<img src="assets/hud/title.gif" width="100%" alt="Title block, sheet ADM-05. Fields read TITLE LOWCACHE — GENERAL ARRANGEMENT, DRAWN lowcache, SHEETS ADM-00 THRU ADM-05, REV 2026-12-17, SCALE NTS, NOTES VOLATILE BY DESIGN, alongside reference links lowcache.co, volatilecache.tech, wiki.volatilecache.tech, volatilecache.app, github.com/lowcache and buymeacoffee.com/lowcache. A terminal prompt types ./volinit --exit and prints // END OF TRANSMISSION — THANK YOU FOR VISITING.">

</div>

<p align="center">
  <a href="https://lowcache.co">lowcache.co</a> ·
  <a href="https://volatilecache.tech">volatilecache.tech</a> ·
  <a href="https://wiki.volatilecache.tech">wiki.volatilecache.tech</a> ·
  <a href="https://volatilecache.app">volatilecache.app</a> ·
  <a href="https://github.com/lowcache">github.com/lowcache</a> ·
  <a href="https://buymeacoffee.com/lowcache">buymeacoffee.com/lowcache</a>
</p>
