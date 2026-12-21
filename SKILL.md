---
name: mascot-explainer-studio
description: Produce broadcast-ready 9:16 Vietnamese mascot explainer videos (TikTok / Facebook Reels / YouTube Shorts) with hand-drawn mascot lip-sync via Rhubarb Lip Sync, staggered 3-tier cards, 20% steady warm BGM, and automated 9-frame + 1:1 close-up QA.
---

# Mascot Explainer Studio Skill

Use this skill whenever the user asks to create a new short-form vertical explainer video in the **Mascot Explainer (3-Tier Cream Grid + Hand-Drawn Talking Mascot)** format, or to swap in a new mascot.

## Workflow
**The single source of truth is `docs/QUY_TRINH_CHUAN.md`** (Vietnamese). This list only summarizes it; on any conflict that document wins.

1. Read `AGENTS.md` and `docs/QUY_TRINH_CHUAN.md`.
2. Topic & script (K0–K2) are **provisional** (see `docs/DIEU_PHOI_NHIEU_TAP.md`): `scripts/script_lint.py` estimates length from the
   measured VieNeu speed in `config/voice_profile.json` (~4.5 words/s, target 45–55 s). The user approves the script before building.
3. Write `episodes/<episode_id>/episode.json` in **schema 2** (example: `examples/tnt04b_ban_etsy_tu_viet_nam/episode.json`; see `docs/DNA.md`):
   one visual beat per sentence; every card/item/VS anchored to a spoken word with `"at"`; image slots declare `aspect`, `meaning`, `forbid`;
   pose matches sentence intent (`pointing` statements, `curious` ONLY questions, `shocked` contrasts, `magnifier` audits, `eureka` solutions, `sign` CTA).
4. Draw missing images: `python scripts/gen_image.py episodes/<id>/episode.json --missing` (9router key via env `NR_KEY`, never printed).
5. Build: `python scripts/build_episode.py episodes/<id>/episode.json [--redraw 2]` — 3 TTS takes/sentence + Whisper pick, compose from word timings,
   AI check of every image in its slot, render, mix, and automatic gates (G2–G10 block incl. G9 unknown numbers and G10 picture-matches-sentence; G1 card-zone coverage only warns; script review gate C0 before building). `-FINAL.mp4` exists **only** if all blocking gates pass.
6. Do NOT self-grade. Hand FINAL + `outputs/<id>/qc/` to an independent checker using `docs/RUBRIC_CHECKER.md`.
7. After the checker passes and the user approves: publish pack `outputs/<id>/PUBLISH.md` (title, caption, hashtags, pinned comment).
