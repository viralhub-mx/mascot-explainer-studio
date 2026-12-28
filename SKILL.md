---
name: mascot-explainer-studio
description: Produce broadcast-ready 9:16 Vietnamese mascot explainer videos (TikTok / Facebook Reels / YouTube Shorts) with hand-drawn mascot lip-sync from the voice loudness (librosa RMS), staggered 3-tier cards, steady BGM at 20% of the voice (approved library only, voice at -14.5 LUFS), and automated 9-frame + 1:1 close-up QA.
---

# Mascot Explainer Studio Skill

Use this skill whenever the user asks to create a new short-form vertical explainer video in the **Mascot Explainer (3-Tier Cream Grid + Hand-Drawn Talking Mascot)** format, or to swap in a new mascot.

## Workflow
**The single source of truth is `docs/QUY_TRINH_CHUAN.md`** (Vietnamese). This list only summarizes it; on any conflict that document wins.

1. Read `AGENTS.md` and `docs/QUY_TRINH_CHUAN.md`.
2. Topic & script (K0–K2) are **provisional** (see `docs/DIEU_PHOI_NHIEU_TAP.md`): `scripts/script_lint.py` estimates length from the
   speed of the voice in use in `config/voice_profile.json` (Quoc Thinh 4.4 words/s, provisional; fallback Hải Đăng 4.46; aim for 45–60 s, hard ceiling: under 120 s; see `docs/GIONG_DOC.md`). The user approves the script before building.
   How to write the narration: `docs/VIET_LOI.md`, the only page with writing rules. `docs/THAM_KHAO_VIET_KICH_BAN.md` is optional reading for people; the machine never feeds it to the writer.
3. Write `episodes/<episode_id>/episode.json` in **schema 2** (new episodes use template v6: `episode.json` + `canh.json`, see `docs/KHUON_V6.md`; made-up examples in `examples/mau_v6_*/`):
   one visual beat per sentence; every card/item/VS anchored to a spoken word with `"at"`; image slots declare `aspect`, `meaning`, `forbid`;
   pose matches sentence intent. Khuôn v6: pick from `python scripts/khuon6.py bang`; `curious`, `pointing`, `shocked`, `magnifier`, `eureka`, `sign` are hidden and blocked. Old templates only (`pointing` statements, `curious` ONLY questions, `shocked` contrasts, `magnifier` audits, `eureka` solutions, `sign` CTA).
4. Draw missing images: `python scripts/gen_image.py episodes/<id>/episode.json --missing` (9router key via env `NR_KEY`, never printed). Models per step and their fallbacks: `config/model_buoc.json`, rules in `docs/MODEL_DU_PHONG.md`.
5. Build: `python scripts/build_episode.py episodes/<id>/episode.json [--redraw 2]` — Quoc Thinh reads the whole script once (no word check, docs/GIONG_DOC.md; fallback Hải Đăng: takes + Whisper pick), compose from word timings,
   AI check of every image in its slot, render, mix, and automatic gates (G2–G10 block incl. G9 unknown numbers and G10 picture-matches-sentence; G1 card-zone coverage only warns; script review gate C0 before building). `-FINAL.mp4` exists **only** if all blocking gates pass.
6. Do NOT self-grade. Hand FINAL + `outputs/<id>/qc/` to an independent checker using `docs/RUBRIC_CHECKER.md`.
7. After the checker passes and the user approves: publish pack `outputs/<id>/PUBLISH.md` (title, caption, hashtags, pinned comment).
