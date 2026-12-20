from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import time
import uuid
from pathlib import Path
from typing import Any

import streamlit as st
import streamlit.components.v1 as components
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
MEDIA_DIR = DATA_DIR / "media"
THUMB_DIR = DATA_DIR / "thumbs"
BACKUP_DIR = DATA_DIR / "backups"
PORTFOLIO_PATH = DATA_DIR / "portfolio.json"

MIN_REQUIRED_UPLOAD_MB = 3072
DEFAULT_CONFIG_UPLOAD_MB = 5120

ASSET_TYPES = ("storyboard", "object", "screenshot")
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi"}

st.set_page_config(
    page_title="영상 & 일러스트 포트폴리오",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9-]+", "-", text.strip().lower()).strip("-")
    return slug or f"proj-{uuid.uuid4().hex[:6]}"


def safe_filename(name: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9._-]", "_", Path(name).name)
    return clean or f"file_{uuid.uuid4().hex[:6]}"


def hash_pw(pw: str) -> str:
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()


def verify_admin(pw: str) -> bool:
    expected = os.environ.get("ADMIN_PASSWORD_HASH", "").strip()
    if not expected:
        try:
            expected = str(st.secrets.get("ADMIN_PASSWORD_HASH", "")).strip()
        except Exception:
            expected = ""
    if not expected:
        return hash_pw(pw) == hash_pw("admin")
    return hash_pw(pw) == expected


def hms_to_sec(hms_str: str, fallback_sec: float = 0.0) -> float:
    if not hms_str or not str(hms_str).strip():
        return float(fallback_sec)
    parts = [p.strip() for p in str(hms_str).strip().split(":")]
    try:
        if len(parts) == 3:
            h, m, s = int(parts[0]), int(parts[1]), float(parts[2])
            return max(0.0, h * 3600 + m * 60 + s)
        if len(parts) == 2:
            m, s = int(parts[0]), float(parts[1])
            return max(0.0, m * 60 + s)
        return max(0.0, float(parts[0]))
    except ValueError:
        return float(fallback_sec)


def sec_to_hms(sec: float) -> str:
    total = max(0, int(round(float(sec))))
    h = total // 3600
    m = (total % 3600) // 60
    s = total % 60
    return f"{h:02d}:{m:02d}:{s:02d}"


def format_tc(sec: float) -> str:
    return sec_to_hms(sec)


def render_hms_inputs(label: str, initial_sec: float, key_prefix: str) -> float:
    total = max(0, int(round(float(initial_sec))))
    init_h = total // 3600
    init_m = (total % 3600) // 60
    init_s = total % 60
    st.markdown(f"**{label}** (`HH:MM:SS`)")
    c1, c2, c3 = st.columns(3)
    h = c1.number_input("시", min_value=0, max_value=99, value=int(init_h), step=1, key=f"{key_prefix}_h")
    m = c2.number_input("분", min_value=0, max_value=59, value=int(init_m), step=1, key=f"{key_prefix}_m")
    s = c3.number_input("초", min_value=0, max_value=59, value=int(init_s), step=1, key=f"{key_prefix}_s")
    return float(h * 3600 + m * 60 + s)


def seed_data() -> dict[str, Any]:
    return {
        "version": 5,
        "creator": {
            "name": "김민우 (Min-woo Kim)",
            "role": "비디오 & 일러스트레이터",
            "bio": "시네마틱 영상 연출, 스토리보드 & 배경 원화",
        },
        "projects": [
            {
                "id": "city-journey",
                "title": "프로젝트: '도시의 여정' (City Journey) — 16:9 시네마틱 애니메이션",
                "credits": "감독 & 원화: 김민우 | 16:9 4K 애니메이션 & 스토리보드 아카이브",
                "tags": ["2D/3D 애니메이션", "스토리보드", "배경 원화"],
                "year": 2026,
                "summary": "비 내리는 골목길을 따라 전개되는 16:9 단편 애니메이션과 콘티·오브젝트 아카이브",
                "video": {
                    "master_path": "",
                    "proxy_path": "",
                    "stream_url": "",
                    "duration_sec": 85.0,
                },
                "assets": [
                    {
                        "id": "sb-01",
                        "type": "storyboard",
                        "title": "00:00:00 — 오프닝 (Opening)",
                        "file_path": "",
                        "thumb_path": "",
                        "start_sec": 0.0,
                        "duration_sec": 6.0,
                        "end_sec": 6.0,
                        "order": 1,
                        "storyboard_group": "오프닝 (Opening)",
                        "objects": ["캐릭터", "포물/소품"],
                        "environments": ["도시 야경", "사이버펑크"],
                        "notes": "Frame 00:00 | 1920x1080",
                    },
                    {
                        "id": "sb-02",
                        "type": "storyboard",
                        "title": "00:00:06 — 골목길 입구",
                        "file_path": "",
                        "thumb_path": "",
                        "start_sec": 6.0,
                        "duration_sec": 8.0,
                        "end_sec": 14.0,
                        "order": 2,
                        "storyboard_group": "액션 보드 (Action Board)",
                        "objects": ["포물/소품", "메카닉"],
                        "environments": ["도시 야경", "실내"],
                        "notes": "Frame 00:06 | 1920x1080",
                    },
                    {
                        "id": "sb-03",
                        "type": "storyboard",
                        "title": "00:00:14 — 비 내리는 밤",
                        "file_path": "",
                        "thumb_path": "",
                        "start_sec": 14.0,
                        "duration_sec": 8.0,
                        "end_sec": 22.0,
                        "order": 3,
                        "storyboard_group": "메인 시퀀스 (Main Sequence)",
                        "objects": ["캐릭터", "포물/소품"],
                        "environments": ["사이버펑크", "도시 야경"],
                        "notes": "ACTIVE FRAME · 1920x1080",
                    },
                    {
                        "id": "obj-01",
                        "type": "object",
                        "title": "주인공 '진' 캐릭터 시트",
                        "file_path": "",
                        "thumb_path": "",
                        "start_sec": 0.0,
                        "duration_sec": 0.0,
                        "end_sec": 0.0,
                        "order": 4,
                        "storyboard_group": "",
                        "objects": ["캐릭터"],
                        "environments": ["실내"],
                        "notes": "캐릭터 디자인 | 원화",
                    },
                    {
                        "id": "scr-01",
                        "type": "screenshot",
                        "title": "비 내리는 서울 골목길 배경",
                        "file_path": "",
                        "thumb_path": "",
                        "start_sec": 14.0,
                        "duration_sec": 8.0,
                        "end_sec": 22.0,
                        "order": 5,
                        "storyboard_group": "메인 시퀀스 (Main Sequence)",
                        "objects": ["포물/소품"],
                        "environments": ["사이버펑크", "도시 야경"],
                        "notes": "배경 원화 | 일러스트",
                    },
                ],
            }
        ],
    }


def load_data() -> dict[str, Any]:
    for d in (DATA_DIR, MEDIA_DIR, THUMB_DIR, BACKUP_DIR):
        d.mkdir(parents=True, exist_ok=True)
    if not PORTFOLIO_PATH.exists():
        data = seed_data()
        save_data(data, backup=False)
        return data
    try:
        raw = json.loads(PORTFOLIO_PATH.read_text(encoding="utf-8"))
        if isinstance(raw, dict) and isinstance(raw.get("projects"), list):
            raw.setdefault("creator", seed_data()["creator"])
            return raw
    except Exception:
        pass
    return seed_data()


def save_data(data: dict[str, Any], backup: bool = True) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    if backup and PORTFOLIO_PATH.exists():
        ts = time.strftime("%Y%m%d_%H%M%S")
        shutil.copy2(PORTFOLIO_PATH, BACKUP_DIR / f"portfolio_{ts}.json")
    tmp = PORTFOLIO_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, PORTFOLIO_PATH)


def resolve_local_path(raw_path: str) -> Path | None:
    if not raw_path or not raw_path.strip():
        return None
    p = Path(raw_path.strip().strip('"').strip("'"))
    if not p.is_absolute():
        p = BASE_DIR / p
    return p if p.exists() else None


def format_size(path: Path | None) -> str:
    if not path or not path.exists():
        return "미확인"
    size = path.stat().st_size
    if size >= 1024**3:
        return f"{size / (1024**3):.2f} GB"
    return f"{size / (1024**2):.1f} MB"


def make_thumbnail(src_path: Path, cache_key: str) -> str:
    THUMB_DIR.mkdir(parents=True, exist_ok=True)
    out_path = THUMB_DIR / f"{cache_key}.jpg"
    if out_path.exists():
        return str(out_path.relative_to(BASE_DIR)).replace("\\", "/")
    if src_path.suffix.lower() in IMAGE_EXTS:
        try:
            with Image.open(src_path) as img:
                rgb = img.convert("RGB")
                rgb.thumbnail((640, 360))
                rgb.save(out_path, "JPEG", quality=84)
            return str(out_path.relative_to(BASE_DIR)).replace("\\", "/")
        except Exception:
            return ""
    return ""


def save_uploaded_stream(project_id: str, subdir: str, uploaded: Any, chunk_size: int = 8 * 1024 * 1024) -> Path:
    target_dir = MEDIA_DIR / slugify(project_id) / subdir
    target_dir.mkdir(parents=True, exist_ok=True)
    fname = safe_filename(uploaded.name)
    out = target_dir / fname
    if out.exists():
        out = target_dir / f"{out.stem}_{uuid.uuid4().hex[:6]}{out.suffix}"
    with open(out, "wb") as fp:
        while True:
            chunk = uploaded.read(chunk_size)
            if not chunk:
                break
            fp.write(chunk)
    try:
        uploaded.seek(0)
    except Exception:
        pass
    return out


def inject_theme_css() -> None:
    st.markdown(
        """
        <style>
          .stApp { background-color: #0e1116; color: #f3f4f6; }
          [data-testid="stSidebar"] { background-color: #141820; border-right: 1px solid #262c38; }
          .proj-title { font-size: 1.55rem; font-weight: 700; margin-bottom: 0.25rem; color: #f9fafb; }
          .proj-credits { color: #9ca3af; font-size: 0.92rem; margin-bottom: 0.55rem; }
          .chip-row { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 14px; }
          .chip { background: #1d222d; border: 1px solid #303746; color: #d1d5db; padding: 3px 10px; border-radius: 6px; font-size: 0.78rem; }
          .strip-header { font-size: 1.02rem; font-weight: 600; margin: 14px 0 8px 0; color: #e5e7eb; }
          .card-box { background: #141820; border: 1px solid #262c38; border-radius: 8px; padding: 10px; margin-bottom: 12px; }
          .card-active { border: 2px solid #ef4444 !important; box-shadow: 0 0 0 1px rgba(239, 68, 68, 0.35); }
          .card-title { font-weight: 600; font-size: 0.92rem; color: #f3f4f6; margin-top: 6px; }
          .card-sub { color: #9ca3af; font-size: 0.78rem; }
          .sync-panel { background: #141820; border: 1px solid #2b3240; border-radius: 10px; padding: 14px; height: 100%; }
          .sync-badge { display: inline-block; background: #ef4444; color: #ffffff; font-size: 0.72rem; font-weight: 700; padding: 2px 8px; border-radius: 999px; margin-bottom: 8px; }
          .fixed-16x9 img { width: 100% !important; aspect-ratio: 16 / 9 !important; object-fit: cover !important; border-radius: 6px; display: block; }
          .placeholder-16x9 { aspect-ratio: 16 / 9; width: 100%; background: #191e28; border: 1px dashed #374151; border-radius: 6px; display: flex; align-items: center; justify-content: center; color: #9ca3af; font-size: 0.82rem; text-align: center; padding: 8px; }
          .creator-card { display: flex; align-items: center; gap: 12px; padding: 8px 0 14px 0; border-bottom: 1px solid #262c38; margin-bottom: 14px; }
          .creator-avatar { width: 48px; height: 48px; border-radius: 999px; background: #232a38; display: flex; align-items: center; justify-content: center; font-weight: 700; color: #f9fafb; border: 1px solid #3b4456; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def collect_facets(project: dict[str, Any]) -> dict[str, list[str]]:
    groups, objs, envs = set(), set(), set()
    for a in project.get("assets", []):
        g = (a.get("storyboard_group") or "").strip()
        if g:
            groups.add(g)
        for o in a.get("objects") or []:
            if str(o).strip():
                objs.add(str(o).strip())
        for e in a.get("environments") or []:
            if str(e).strip():
                envs.add(str(e).strip())
    return {"groups": sorted(groups), "objects": sorted(objs), "environments": sorted(envs)}


def get_clip_range(sb: dict[str, Any]) -> tuple[float, float]:
    start_s = max(0.0, float(sb.get("start_sec", 0.0)))
    if "duration_sec" in sb and float(sb.get("duration_sec", 0.0)) > 0:
        dur = float(sb["duration_sec"])
        return start_s, start_s + dur
    end_s = max(start_s, float(sb.get("end_sec", start_s)))
    return start_s, end_s


def render_uniform_image(item: dict[str, Any], active: bool = False) -> None:
    thumb = resolve_local_path(item.get("thumb_path", "")) or resolve_local_path(item.get("file_path", ""))
    st.markdown("<div class='fixed-16x9'>", unsafe_allow_html=True)
    if thumb and thumb.suffix.lower() in IMAGE_EXTS:
        st.image(str(thumb), use_container_width=True)
    else:
        badge = "ACTIVE FRAME" if active else (item.get("type") or "MEDIA").upper()
        st.markdown(
            f"<div class='placeholder-16x9'>{badge}<br/>{item.get('title', '미등록')}</div>",
            unsafe_allow_html=True,
        )
    st.markdown("</div>", unsafe_allow_html=True)


def _read_query_time_sec() -> float | None:
    try:
        qp = st.query_params
        raw = qp.get("t")
        if raw is None:
            return None
        val = float(raw)
        return val if val >= 0 else None
    except Exception:
        return None


def _write_query_time_sec(sec: float) -> None:
    try:
        st.query_params["t"] = f"{max(0.0, float(sec)):.2f}"
    except Exception:
        pass


def render_live_sync_video(
    play_p: Path | None,
    stream_url: str,
    storyboards: list[dict[str, Any]],
    cur_sec: float,
    project_id: str,
) -> float:
    left_col, right_col = st.columns([1.45, 1.0], gap="large")
    sb_payload = []
    for sb in storyboards:
        s, e = get_clip_range(sb)
        sb_payload.append({
            "id": sb.get("id", ""),
            "title": sb.get("title", ""),
            "start_sec": s,
            "end_sec": e,
            "duration_sec": max(0.0, e - s),
            "group": sb.get("storyboard_group", ""),
            "notes": sb.get("notes", ""),
        })

    synced_sec = float(cur_sec)

    with left_col:
        has_local_video = bool(play_p and play_p.suffix.lower() in VIDEO_EXTS)
        local_size_mb = (play_p.stat().st_size / (1024 * 1024)) if has_local_video else 0.0

        # For smaller local videos (< 350MB) or stream_url, render JS-synced HTML5 <video> with live timeupdate & query-param sync
        if stream_url or (has_local_video and local_size_mb <= 350):
            import base64
            if has_local_video:
                mime = "video/mp4"
                ext = play_p.suffix.lower()
                if ext == ".mov":
                    mime = "video/quicktime"
                elif ext == ".webm":
                    mime = "video/webm"
                raw_b64 = base64.b64encode(play_p.read_bytes()).decode("ascii")
                video_src = f"data:{mime};base64,{raw_b64}"
                src_label = f"`{play_p.name}` ({format_size(play_p)})"
            else:
                video_src = stream_url
                src_label = f"`{stream_url}`"

            embed_html = f"""
            <div style="width:100%;background:#090b0f;border-radius:10px;overflow:hidden;border:1px solid #262c38;">
              <video id="syncVid_{project_id}" src="{video_src}" controls preload="metadata"
                     style="width:100%;aspect-ratio:16/9;display:block;background:#000;"></video>
            </div>
            <div id="syncBar_{project_id}" style="margin-top:8px;padding:10px 12px;background:#141820;border:1px solid #2b3240;border-radius:8px;color:#e5e7eb;font-size:13px;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
              <span id="syncInfo_{project_id}">재생바 동기화 대기 중...</span>
              <button id="syncCommit_{project_id}" type="button"
                      style="background:#ef4444;color:#fff;border:none;border-radius:6px;padding:5px 10px;font-size:12px;font-weight:600;cursor:pointer;">
                현재 재생바 위치로 콘티/마킹 동기화
              </button>
            </div>
            <script>
              (function() {{
                const vid = document.getElementById("syncVid_{project_id}");
                const info = document.getElementById("syncInfo_{project_id}");
                const btn = document.getElementById("syncCommit_{project_id}");
                const cuts = {json.dumps(sb_payload, ensure_ascii=False)};
                let targetSec = {float(cur_sec)};
                let lastPush = 0;

                function fmt(sec) {{
                  const s = Math.max(0, Math.floor(sec));
                  const h = String(Math.floor(s / 3600)).padStart(2, "0");
                  const m = String(Math.floor((s % 3600) / 60)).padStart(2, "0");
                  const r = String(s % 60).padStart(2, "0");
                  return `${{h}}:${{m}}:${{r}}`;
                }}

                function renderSync() {{
                  if (!vid) return;
                  const t = vid.currentTime || 0;
                  const hit = cuts.find(c => t >= c.start_sec && t < c.end_sec) || null;
                  info.innerHTML = hit
                    ? `<b>재생바 ${{fmt(t)}}</b> · 싱크: <b>${{hit.title}}</b> <span style="color:#9ca3af;">(길이 ${{fmt(hit.duration_sec)}})</span>`
                    : `<b>재생바 ${{fmt(t)}}</b> · 연결된 콘티 없음`;
                }}

                function pushToUrl(force) {{
                  if (!vid) return;
                  const now = Date.now();
                  if (!force && now - lastPush < 900) return;
                  lastPush = now;
                  try {{
                    const url = new URL(window.parent.location.href);
                    url.searchParams.set("t", (vid.currentTime || 0).toFixed(2));
                    window.parent.history.replaceState({{}}, "", url.toString());
                  }} catch (e) {{}}
                }}

                if (vid) {{
                  vid.addEventListener("loadedmetadata", () => {{
                    if (targetSec > 0 && Math.abs(vid.currentTime - targetSec) > 0.6) {{
                      vid.currentTime = targetSec;
                    }}
                    renderSync();
                  }});
                  vid.addEventListener("seeked", () => {{
                    renderSync();
                    pushToUrl(true);
                  }});
                  vid.addEventListener("timeupdate", () => {{
                    renderSync();
                    pushToUrl(false);
                  }});
                  if (btn) {{
                    btn.addEventListener("click", () => {{
                      const t = (vid.currentTime || 0).toFixed(2);
                      const url = new URL(window.parent.location.href);
                      url.searchParams.set("t", t);
                      window.parent.location.assign(url.toString());
                    }});
                  }}
                }}
              }})();
            </script>
            """
            components.html(embed_html, height=530)
            st.caption(f"재생 소스: {src_label} · 영상 재생바를 움직인 뒤 **현재 재생바 위치로 콘티/마킹 동기화**를 누르면 슬라이더·마킹·우측 패널이 해당 초로 맞춰집니다.")
        elif has_local_video:
            st.video(str(play_p), start_time=int(cur_sec))
            st.caption(f"대용량 로컬 영상: `{play_p.name}` ({format_size(play_p)}) · 아래 슬라이더로 재생바 위치를 동기화하세요.")
        else:
            st.markdown(
                "<div class='placeholder-16x9' style='min-height:320px;'>"
                "영상을 업로드하면 여기에 바로 표시됩니다.</div>",
                unsafe_allow_html=True,
            )

    active_sb = None
    for sb in storyboards:
        s, e = get_clip_range(sb)
        if s <= synced_sec < e:
            active_sb = sb
            break
    if active_sb is None and storyboards:
        last_s, last_e = get_clip_range(storyboards[-1])
        if synced_sec >= last_e:
            active_sb = storyboards[-1]

    with right_col:
        st.markdown("<div class='sync-panel'>", unsafe_allow_html=True)
        st.markdown("<span class='sync-badge'>SYNCED STORYBOARD</span>", unsafe_allow_html=True)
        if active_sb:
            s, e = get_clip_range(active_sb)
            render_uniform_image(active_sb, active=True)
            st.markdown(f"### {active_sb.get('title', '제목 없음')}")
            st.caption(f"시작 {format_tc(s)} · 길이 {format_tc(max(0.0, e - s))} · 종료 {format_tc(e)}")
            if active_sb.get("notes"):
                st.write(active_sb["notes"])
        else:
            st.markdown("<div class='placeholder-16x9'>현재 재생바 위치에 해당하는 콘티가 없습니다.</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
    return synced_sec


def render_portfolio_view(data: dict[str, Any]) -> None:
    projects = data.get("projects", [])
    if not projects:
        st.info("등록된 프로젝트가 없습니다. 관리자 모드에서 프로젝트를 생성하세요.")
        return

    creator = data.get("creator", {})
    with st.sidebar:
        st.markdown(
            f"""
            <div class="creator-card">
              <div class="creator-avatar">KM</div>
              <div>
                <div style="font-weight:700;font-size:0.98rem;">{creator.get("name", "크리에이터")}</div>
                <div style="color:#9ca3af;font-size:0.78rem;">{creator.get("role", "")}</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        proj_labels = [p.get("title", p["id"]) for p in projects]
        selected_proj_idx = st.selectbox("프로젝트 (Project)", range(len(projects)), format_func=lambda i: proj_labels[i])
        project = projects[selected_proj_idx]
        facets = collect_facets(project)

        st.markdown("**스토리보드 (Storyboard)**")
        selected_groups: list[str] = []
        for g in facets["groups"]:
            if st.checkbox(g, value=True, key=f"chk_grp_{project['id']}_{g}"):
                selected_groups.append(g)

        selected_objs = st.multiselect("오브젝트 (Object)", facets["objects"], key=f"ms_obj_{project['id']}")
        selected_envs = st.multiselect("환경/배경 (Environment)", facets["environments"], key=f"ms_env_{project['id']}")

        st.divider()
        admin_toggle = st.toggle("관리자 모드 (Admin Mode)", value=st.session_state.get("show_admin", False))
        st.session_state["show_admin"] = admin_toggle

    if st.session_state.get("show_admin", False):
        render_admin_panel(data, project)
        return

    st.markdown(f"<div class='proj-title'>{project.get('title', '')}</div>", unsafe_allow_html=True)
    if project.get("credits"):
        st.markdown(f"<div class='proj-credits'>{project['credits']}</div>", unsafe_allow_html=True)
    tags = project.get("tags") or []
    if tags:
        chips = "".join([f"<span class='chip'>{t}</span>" for t in tags])
        st.markdown(f"<div class='chip-row'>{chips}</div>", unsafe_allow_html=True)

    assets = project.get("assets", [])
    storyboards = sorted(
        [a for a in assets if a.get("type") == "storyboard"],
        key=lambda x: (float(x.get("start_sec", 0)), int(x.get("order", 999))),
    )
    if selected_groups:
        filtered_sbs = [
            sb for sb in storyboards
            if (sb.get("storyboard_group") or "") in selected_groups or not (sb.get("storyboard_group") or "").strip()
        ]
    else:
        filtered_sbs = []

    vid = project.get("video") or {}
    master_p = resolve_local_path(vid.get("master_path", ""))
    proxy_p = resolve_local_path(vid.get("proxy_path", ""))
    stream_url = (vid.get("stream_url") or "").strip()
    play_p = proxy_p or master_p
    duration = float(vid.get("duration_sec") or 85.0)

    state_key = f"play_sec_{project['id']}"
    st.session_state.setdefault(state_key, 0.0)
    q_sec = _read_query_time_sec()
    if q_sec is not None and abs(q_sec - float(st.session_state[state_key])) > 0.25:
        st.session_state[state_key] = min(max(duration, 1.0), float(q_sec))
    cur_sec = float(st.session_state[state_key])

    render_live_sync_video(play_p, stream_url, filtered_sbs, cur_sec, project["id"])

    c1, c2, c3, c4 = st.columns([1.2, 1.2, 6.2, 1.8])
    with c1:
        if st.button("◀ 이전 컷", use_container_width=True):
            prevs = [s for s in filtered_sbs if get_clip_range(s)[0] < cur_sec - 0.5]
            st.session_state[state_key] = get_clip_range(prevs[-1])[0] if prevs else 0.0
            st.rerun()
    with c2:
        if st.button("다음 컷 ▶", use_container_width=True):
            nexts = [s for s in filtered_sbs if get_clip_range(s)[0] > cur_sec + 0.5]
            if nexts:
                st.session_state[state_key] = get_clip_range(nexts[0])[0]
                st.rerun()
    with c3:
        scrub = st.slider(
            "재생바 위치 (초)",
            0.0,
            max(duration, 1.0),
            min(cur_sec, max(duration, 1.0)),
            step=0.5,
            label_visibility="collapsed",
        )
        if scrub != cur_sec:
            st.session_state[state_key] = float(scrub)
            _write_query_time_sec(float(scrub))
            cur_sec = float(scrub)
    with c4:
        st.markdown(
            f"<div style='text-align:right;font-family:monospace;padding-top:6px;'>{format_tc(cur_sec)} / {format_tc(duration)}</div>",
            unsafe_allow_html=True,
        )

    st.markdown("<div class='strip-header'>스토리보드 동기화 스트립 (Synchronized Storyboard Strip)</div>", unsafe_allow_html=True)
    active_sb = None
    for sb in filtered_sbs:
        s, e = get_clip_range(sb)
        if s <= cur_sec < e:
            active_sb = sb
            break
    if active_sb is None and filtered_sbs and cur_sec >= get_clip_range(filtered_sbs[-1])[1]:
        active_sb = filtered_sbs[-1]

    if filtered_sbs:
        strip_cols = st.columns(min(len(filtered_sbs), 6))
        for idx, sb in enumerate(filtered_sbs[:6]):
            s, e = get_clip_range(sb)
            is_act = active_sb is not None and sb.get("id") == active_sb.get("id")
            with strip_cols[idx % len(strip_cols)]:
                cls = "card-box card-active" if is_act else "card-box"
                st.markdown(f"<div class='{cls}'>", unsafe_allow_html=True)
                render_uniform_image(sb, active=is_act)
                st.markdown(f"<div class='card-sub'>{sb.get('title', '')}</div>", unsafe_allow_html=True)
                st.markdown("</div>", unsafe_allow_html=True)
                btn_lbl = "▶ 싱크 중" if is_act else f"{format_tc(s)} 이동"
                if st.button(btn_lbl, key=f"strip_{project['id']}_{sb.get('id')}_{idx}", use_container_width=True):
                    st.session_state[state_key] = s
                    st.rerun()
    else:
        st.caption("선택된 스토리보드 그룹에 해당하는 컷이 없습니다.")

    tabs = st.tabs(["오브젝트 (Objects)", "스크린샷 (Screenshots)"])
    for tab, t_type in zip(tabs, ["object", "screenshot"]):
        with tab:
            items = [a for a in assets if a.get("type") == t_type]
            if selected_objs:
                items = [a for a in items if set(a.get("objects") or []) & set(selected_objs)]
            if selected_envs:
                items = [a for a in items if set(a.get("environments") or []) & set(selected_envs)]
            if not items:
                st.caption("해당 필터 조건에 맞는 항목이 없습니다.")
                continue
            grid_cols = st.columns(4)
            for idx, item in enumerate(items):
                with grid_cols[idx % 4]:
                    st.markdown("<div class='card-box'>", unsafe_allow_html=True)
                    render_uniform_image(item)
                    st.markdown(f"<div class='card-title'>{item.get('title', '')}</div>", unsafe_allow_html=True)
                    if item.get("notes"):
                        st.markdown(f"<div class='card-sub'>{item['notes']}</div>", unsafe_allow_html=True)
                    st.markdown("</div>", unsafe_allow_html=True)


def render_admin_panel(data: dict[str, Any], project: dict[str, Any]) -> None:
    st.subheader("관리자 모드 — 재생바 기준 콘티 길이 지정 / 영상 업로드")
    st.caption(f"권장 업로드 한도: 최소 {MIN_REQUIRED_UPLOAD_MB}MB(3GB) 이상 · config.toml 기본 {DEFAULT_CONFIG_UPLOAD_MB}MB(5GB)")
    if not st.session_state.get("is_admin", False):
        with st.form("admin_login"):
            pw = st.text_input("관리자 비밀번호 (기본값: admin)", type="password")
            if st.form_submit_button("로그인"):
                if verify_admin(pw):
                    st.session_state["is_admin"] = True
                    st.rerun()
                else:
                    st.error("비밀번호가 올바르지 않습니다.")
        return

    if st.button("로그아웃"):
        st.session_state["is_admin"] = False
        st.rerun()

    vid = project.setdefault("video", {})
    duration = float(vid.get("duration_sec") or 85.0)
    state_key = f"play_sec_{project['id']}"
    q_sec = _read_query_time_sec()
    if q_sec is not None and abs(q_sec - float(st.session_state.get(state_key, 0.0))) > 0.25:
        st.session_state[state_key] = min(max(duration, 1.0), float(q_sec))
    cur_sec = float(st.session_state.get(state_key, 0.0))

    t_vid, t_asset, t_tl, t_proj = st.tabs([
        "영상 업로드 및 길이",
        "재생바 위치 기준 콘티 추가",
        "콘티 길이 일괄 편집",
        "새 프로젝트 생성",
    ])

    with t_vid:
        uploaded_vid = st.file_uploader(
            "영상 업로드 (업로드 즉시 재생바/콘티 기준 영상으로 연결)",
            type=["mp4", "mov", "m4v", "webm", "mkv"],
            accept_multiple_files=False,
        )
        if uploaded_vid is not None:
            saved = save_uploaded_stream(project["id"], "videos", uploaded_vid)
            rel = str(saved.relative_to(BASE_DIR)).replace("\\", "/")
            vid["proxy_path"] = rel
            save_data(data)
            st.success(f"업로드 완료: {rel}")
            st.video(str(saved), start_time=int(cur_sec))

        with st.form("video_config_form"):
            master_path = st.text_input("원본 영상 로컬 경로", value=vid.get("master_path", ""))
            proxy_path = st.text_input("재생용 영상 경로", value=vid.get("proxy_path", ""))
            stream_url = st.text_input("스트리밍 URL (선택)", value=vid.get("stream_url", ""))
            duration_sec = render_hms_inputs("전체 영상 길이", duration, f"vid_dur_{project['id']}")
            if st.form_submit_button("영상 설정 저장"):
                vid["master_path"] = master_path.strip()
                vid["proxy_path"] = proxy_path.strip()
                vid["stream_url"] = stream_url.strip()
                vid["duration_sec"] = float(duration_sec)
                save_data(data)
                st.success("영상 정보가 저장되었습니다.")
                st.rerun()

    with t_asset:
        play_p = resolve_local_path(vid.get("proxy_path", "")) or resolve_local_path(vid.get("master_path", ""))
        if play_p and play_p.suffix.lower() in VIDEO_EXTS:
            st.video(str(play_p), start_time=int(cur_sec))

        mark1_key = f"mark1_sec_{project['id']}"
        mark2_key = f"mark2_sec_{project['id']}"
        st.session_state.setdefault(mark1_key, float(cur_sec))
        st.session_state.setdefault(mark2_key, min(float(duration), float(cur_sec) + 6.0))

        playhead_sec = st.slider(
            "재생바 위치 (초)",
            0.0,
            max(duration, 1.0),
            min(cur_sec, max(duration, 1.0)),
            step=0.5,
            key=f"admin_playhead_{project['id']}",
        )
        if float(playhead_sec) != cur_sec:
            st.session_state[state_key] = float(playhead_sec)
            _write_query_time_sec(float(playhead_sec))

        m_col1, m_col2, m_col3 = st.columns(3)
        with m_col1:
            if st.button("📍 위치 1 마킹 (시작)", use_container_width=True, key=f"btn_m1_{project['id']}"):
                st.session_state[mark1_key] = float(playhead_sec)
                st.rerun()
        with m_col2:
            if st.button("📍 위치 2 마킹 (끝)", use_container_width=True, key=f"btn_m2_{project['id']}"):
                st.session_state[mark2_key] = float(playhead_sec)
                st.rerun()
        with m_col3:
            if st.button("↺ 마킹 초기화", use_container_width=True, key=f"btn_m_reset_{project['id']}"):
                st.session_state[mark1_key] = float(playhead_sec)
                st.session_state[mark2_key] = min(float(duration), float(playhead_sec) + 6.0)
                st.rerun()

        m1 = float(st.session_state[mark1_key])
        m2 = float(st.session_state[mark2_key])
        start_s = min(m1, m2)
        end_s = max(m1, m2)
        clip_len_sec = max(0.0, end_s - start_s)

        st.info(
            f"위치 1: **{format_tc(m1)}** · 위치 2: **{format_tc(m2)}** "
            f"→ 적용 구간 **{format_tc(start_s)} ~ {format_tc(end_s)}** (길이 **{format_tc(clip_len_sec)}**)"
        )

        with st.form("add_asset_form"):
            atype = st.selectbox("자산 유형", list(ASSET_TYPES))
            title = st.text_input("제목")
            uploads = st.file_uploader("이미지/콘티 업로드", type=["png", "jpg", "jpeg", "webp"], accept_multiple_files=True)
            group = st.text_input("콘티 그룹", value="메인 시퀀스 (Main Sequence)")
            objs = st.text_input("오브젝트 태그 (쉼표 구분)")
            envs = st.text_input("환경 태그 (쉼표 구분)")
            notes = st.text_input("메모/캡션")
            if st.form_submit_button("위치 1·2 마킹 기준으로 등록"):
                assets = project.setdefault("assets", [])
                obj_list = [x.strip() for x in objs.split(",") if x.strip()]
                env_list = [x.strip() for x in envs.split(",") if x.strip()]
                dur_val = float(clip_len_sec) if atype == "storyboard" else 0.0
                end_val = float(end_s) if atype == "storyboard" else 0.0
                if atype == "storyboard" and dur_val <= 0:
                    st.error("위치 1과 위치 2가 같습니다. 다른 위치로 마킹해 길이를 지정하세요.")
                else:
                    if uploads:
                        for i, up in enumerate(uploads):
                            saved = save_uploaded_stream(project["id"], atype, up)
                            rel = str(saved.relative_to(BASE_DIR)).replace("\\", "/")
                            thumb = make_thumbnail(saved, f"{project['id']}_{saved.stem}_{uuid.uuid4().hex[:6]}")
                            assets.append({
                                "id": f"{atype[:3]}-{uuid.uuid4().hex[:6]}",
                                "type": atype,
                                "title": f"{title.strip()} #{i+1}" if title.strip() and len(uploads) > 1 else (title.strip() or up.name),
                                "file_path": rel,
                                "thumb_path": thumb,
                                "start_sec": float(start_s),
                                "duration_sec": dur_val,
                                "end_sec": end_val,
                                "order": len(assets) + 1,
                                "storyboard_group": group.strip(),
                                "objects": obj_list,
                                "environments": env_list,
                                "notes": notes.strip(),
                            })
                    else:
                        assets.append({
                            "id": f"{atype[:3]}-{uuid.uuid4().hex[:6]}",
                            "type": atype,
                            "title": title.strip() or f"{format_tc(start_s)} 콘티",
                            "file_path": "",
                            "thumb_path": "",
                            "start_sec": float(start_s),
                            "duration_sec": dur_val,
                            "end_sec": end_val,
                            "order": len(assets) + 1,
                            "storyboard_group": group.strip(),
                            "objects": obj_list,
                            "environments": env_list,
                            "notes": notes.strip(),
                        })
                    save_data(data)
                    st.success("위치 1·2 마킹 기준 콘티가 등록되었습니다.")
                    st.rerun()

    with t_tl:
        sbs = [a for a in project.get("assets", []) if a.get("type") == "storyboard"]
        if sbs:
            with st.form("tl_edit_form"):
                for sb in sbs:
                    s, e = get_clip_range(sb)
                    st.markdown(f"**{sb.get('title')}** (시작 {format_tc(s)})")
                    c1, c2, c3 = st.columns([2, 2, 3])
                    new_len = hms_to_sec(
                        c1.text_input("길이 (HH:MM:SS)", value=sec_to_hms(max(0.0, e - s)), key=f"tl_len_{sb['id']}"),
                        max(0.0, e - s),
                    )
                    sb["duration_sec"] = float(new_len)
                    sb["end_sec"] = float(s + new_len)
                    sb["order"] = c2.number_input("순서", 1, 9999, int(sb.get("order", 1)), step=1, key=f"tl_o_{sb['id']}")
                    sb["storyboard_group"] = c3.text_input("그룹", str(sb.get("storyboard_group", "")), key=f"tl_g_{sb['id']}")
                if st.form_submit_button("길이 일괄 저장"):
                    save_data(data)
                    st.success("저장되었습니다.")
                    st.rerun()

    with t_proj:
        with st.form("create_proj_form"):
            p_title = st.text_input("프로젝트 제목")
            p_credits = st.text_input("크레딧", value="감독 & 원화: 김민우")
            p_tags = st.text_input("태그 (쉼표 구분)", value="2D/3D 애니메이션, 스토리보드")
            p_year = st.number_input("연도", 1990, 2100, 2026)
            if st.form_submit_button("프로젝트 생성"):
                if p_title.strip():
                    pid = slugify(p_title)
                    if pid in {p["id"] for p in data["projects"]}:
                        pid = f"{pid}-{uuid.uuid4().hex[:4]}"
                    data["projects"].append({
                        "id": pid,
                        "title": p_title.strip(),
                        "credits": p_credits.strip(),
                        "tags": [t.strip() for t in p_tags.split(",") if t.strip()],
                        "year": int(p_year),
                        "summary": "",
                        "video": {"master_path": "", "proxy_path": "", "stream_url": "", "duration_sec": 60.0},
                        "assets": [],
                    })
                    save_data(data)
                    st.success("새 프로젝트가 생성되었습니다.")
                    st.rerun()


def main() -> None:
    inject_theme_css()
    data = load_data()
    render_portfolio_view(data)


if __name__ == "__main__":
    main()
