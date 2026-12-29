"""active.py — thư mục làm việc RIÊNG của tập đang dựng (Sếp duyệt 20/12/2026: chạy 2–3 tập cùng lúc).

Trước đây mọi tập ghi chung `remotion-app/src/active_episode/` (scene/lipsync/beats/timings/episode.json) và
`remotion-app/public/active_episode/voice.mp3` -> 2 tập dựng cùng lúc ghi đè nhau. Giờ mỗi tập có:

  src_dir(id)  = outputs/<id>/_active/                  scene.json, timings.json, lipsync.json, beats.json, episode.json
  pub_dir(id)  = remotion-app/public/active/<id>/       voice.mp3 (Remotion đọc bằng staticFile)

Remotion KHÔNG còn đọc file chung: mỗi lệnh `npx remotion …` nhận `--props=<src_dir>/remotion_props.json`
({scene, lipsync, beats, voiceSrc}); `MascotExplainer.tsx` dùng props, chỉ khi không có props mới rơi về
`src/active_episode/` (Remotion Studio / bản mẫu rỗng cho tsc).

Tập đang dựng của 1 tiến trình: biến môi trường VH_ACTIVE_EP (build_episode / make_episode đặt; tiến trình con kế thừa).
Không có VH_ACTIVE_EP -> thư mục chung cũ (giữ chạy được các lệnh lẻ cũ).
"""
import json
import os
import platform
from pathlib import Path
import vh_paths  # noqa: E402  nơi ghi kết quả: $VH_JOB_DIR/work (item 47) hoặc outputs/

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "remotion-app"
ENV = "VH_ACTIVE_EP"
FILES = ("scene", "lipsync", "beats")


def current(ep_id: str | None = None) -> str | None:
    return ep_id or os.environ.get(ENV) or None


def use(ep_id: str) -> None:
    """mark ep_id as THE episode of this process (and of every child process)"""
    os.environ[ENV] = ep_id


def src_dir(ep_id: str | None = None) -> Path:
    i = current(ep_id)
    base = Path(os.environ.get("VH_ACTIVE_BASE") or vh_paths.out_root())  # VH_ACTIVE_BASE: chỉ dùng cho test
    return base / i / "_active" if i else APP / "src" / "active_episode"


def pub_dir(ep_id: str | None = None) -> Path:
    i = current(ep_id)
    return APP / "public" / "active" / i if i else APP / "public" / "active_episode"


def voice_static(ep_id: str | None = None) -> str:
    """path of voice.mp3 relative to remotion-app/public (staticFile)"""
    return pub_dir(ep_id).relative_to(APP / "public").as_posix() + "/voice.mp3"


def ensure(ep_id: str | None = None) -> tuple[Path, Path]:
    s, p = src_dir(ep_id), pub_dir(ep_id)
    s.mkdir(parents=True, exist_ok=True)
    p.mkdir(parents=True, exist_ok=True)
    return s, p


def props_file(ep_id: str | None = None, extra: dict | None = None) -> Path:
    """write <src_dir>/remotion_props.json from the episode's own files (missing ones are left out -> TSX fallback)"""
    s = src_dir(ep_id)
    s.mkdir(parents=True, exist_ok=True)
    props = {"voiceSrc": voice_static(ep_id), "activeEp": current(ep_id) or ""}
    for name in FILES:
        f = s / f"{name}.json"
        if f.exists():
            props[name] = json.loads(f.read_text(encoding="utf-8"))
    if (props.get("scene") or {}).get("buaDau"):  # búa mở màn của khuôn v5 dùng bộ vẽ búa của khuôn v6, bộ đó đọc dữ liệu ở "k6"
        props["k6"] = props["scene"]["buaDau"]["k6"]
    props.update(extra or {})
    out = s / "remotion_props.json"
    tmp = out.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
    tmp.replace(out)
    return out


def props_args(ep_id: str | None = None, extra: dict | None = None) -> list[str]:
    """extra args for `npx remotion render|still`: this episode's scene / beak cues / beats / voice"""
    return [f"--props={props_file(ep_id, extra)}"]


def tao_mau(dich: Path | None = None) -> list[str]:
    """chép file mẫu rỗng cho file nào còn thiếu trong src/active_episode/ (không nằm trong git). MascotExplainer.tsx import thẳng các file này, mà khuôn nào
    cũng dùng MascotExplainer.tsx, nên thiếu là Remotion không đóng gói được. File đã có thì không bao giờ ghi đè, kể cả khi hai tiến trình cùng tạo.
    -> tên các file vừa tạo"""
    dich = dich or APP / "src" / "active_episode"
    dich.mkdir(parents=True, exist_ok=True)
    made = []
    for f in sorted((APP / "src" / "active_episode.template").glob("*.json")):
        if (dich / f.name).exists():
            continue
        tmp = dich / f".{f.name}.{os.getpid()}.tmp"
        tmp.write_bytes(f.read_bytes())
        try:
            os.link(tmp, dich / f.name)  # chỉ thành khi file chưa có, và hiện ra là đã đủ nội dung
            made.append(f.name)
        except FileExistsError:
            pass
        finally:
            tmp.unlink()
    return made


def remotion(*args) -> list[str]:
    """dòng lệnh `npx remotion …`. Mọi script gọi Remotion qua đây, nhờ vậy worktree mới tinh luôn có đủ file mẫu trước khi đóng gói"""
    tao_mau()
    return ["npx.cmd" if platform.system() == "Windows" else "npx", "remotion", *map(str, args)]


def adopt_legacy(ep_id: str) -> list[str]:
    """one-time move to the per-episode folders: an episode built before (data still in the shared active_episode/ and
    the shared scene/episode is THIS episode) -> copy its files over, so --skip-tts / --qa-only keep working. Copies only
    missing files, never deletes the old ones."""
    import shutil
    old_src, old_pub = APP / "src" / "active_episode", APP / "public" / "active_episode"
    s, p = ensure(ep_id)
    try:
        who = json.loads((old_src / "scene.json").read_text(encoding="utf-8")).get("id")
    except Exception:  # noqa: BLE001
        who = None
    if who != ep_id:
        return []
    made = []
    for f in ("scene", "timings", "lipsync", "beats", "episode"):
        if (old_src / f"{f}.json").exists() and not (s / f"{f}.json").exists():
            shutil.copy2(old_src / f"{f}.json", s / f"{f}.json")
            made.append(f"{f}.json")
    if (old_pub / "voice.mp3").exists() and not (p / "voice.mp3").exists():
        shutil.copy2(old_pub / "voice.mp3", p / "voice.mp3")
        made.append("voice.mp3")
    return made
