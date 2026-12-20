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

ASSET_TYPES = ("storyboard", "object", "screenshot", "video")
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
    h = c1.number_input("시간(시)", min_value=0, max_value=99, value=int(init_h), step=1, key=f"{key_prefix}_h")
    m = c2.number_input("분", min_value=0, max_value=59, value=int(init_m), step=1, key=f"{key_prefix}_m")
    s = c3.number_input("초", min_value=0, max_value=59, value=int(init_s), step=1, key=f"{key_prefix}_s")
    return float(h * 3600 + m * 60 + s)


def seed_data() -> dict[str, Any]:
    return {
        "version": 4,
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
                        "title": "00:00:01 — 오프닝 (Opening)",
                        "file_path": "",
                        "thumb_path": "",
                        "start_sec": 0.0,
                        "end_sec": 6.0,
                        "order": 1,
                        "storyboard_group": "오프닝 (Opening)",
                        "objects": ["캐릭터", "포물/소품"],
                        "environments": ["도시 야경", "사이버펑크"],
                        "notes": "Frame 00:01 | 1920x1080",
                    },
                    {
                        "id": "sb-02",
                        "type": "storyboard",
                        "title": "00:00:06 — 골목길 입구",
                        "file_path": "",
                        "thumb_path": "",
                        "start_sec": 6.0,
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
                        "end_sec": 22.0,
                        "order": 3,
                        "storyboard_group": "메인 시퀀스 (Main Sequence)",
                        "objects": ["캐릭터", "포물/소품"],
                        "environments": ["사이버펑크", "도시 야경"],
                        "notes": "ACTIVE FRAME · 1920x1080",
                    },
                    {
                        "id": "sb-04",
                        "type": "storyboard",
                        "title": "00:00:22 — 빌딩 숲 조망",
                        "file_path": "",
                        "thumb_path": "",
                        "start_sec": 22.0,
                        "end_sec": 31.0,
                        "order": 4,
                        "storyboard_group": "메인 시퀀스 (Main Sequence)",
                        "objects": ["탈것"],
                        "environments": ["자연/야외", "도시 야경"],
                        "notes": "Frame 00:22 | 1920x1080",
                    },
                    {
                        "id": "sb-05",
                        "type": "storyboard",
                        "title": "00:00:31 — 캐릭터 클로즈업",
                        "file_path": "",
                        "thumb_path": "",
                        "start_sec": 31.0,
                        "end_sec": 45.0,
                        "order": 5,
                        "storyboard_group": "액션 보드 (Action Board)",
                        "objects": ["캐릭터"],
                        "environments": ["실내"],
                        "notes": "Frame 00:31 | 1920x1080",
                    },
                    {
                        "id": "obj-01",
                        "type": "object",
                        "title": "주인공 '진' 캐릭터 시트",
                        "file_path": "",
                        "thumb_path": "",
                        "start_sec": 0.0,
                        "end_sec": 0.0,
                        "order": 6,
                        "storyboard_group": "",
                        "objects": ["캐릭터"],
                        "environments": ["실내"],
                        "notes": "캐릭터 디자인 | 원화",
                    },
                    {
                        "id": "obj-02",
                        "type": "object",
                        "title": "거리 디테일 프롭 & 소품",
                        "file_path": "",
                        "thumb_path": "",
                        "start_sec": 0.0,
                        "end_sec": 0.0,
                        "order": 7,
                        "storyboard_group": "",
                        "objects": ["포물/소품", "메카닉"],
                        "environments": ["도시 야경"],
                        "notes": "프롭 디자인",
                    },
                    {
                        "id": "scr-01",
                        "type": "screenshot",
                        "title": "비 내리는 서울 골목길 배경",
                        "file_path": "",
                        "thumb_path": "",
                        "start_sec": 14.0,
                        "end_sec": 22.0,
                        "order": 8,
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
          .stApp {
            background-color: #0e1116;
            color: #f3f4f6;
          }
          [data-testid="stSidebar"] {
            background-color: #141820;
            border-right: 1px solid #262c38;
          }
          .proj-title {
            font-size: 1.55rem;
            font-weight: 700;
            margin-bottom: 0.25rem;
            color: #f9fafb;
          }
          .proj-credits {
            color: #9ca3af;
            font-size: 0.92rem;
            margin-bottom: 0.55rem;
          }
          .chip-row {
            display: flex;
            flex-wrap: wrap;
            gap: 6px;
            margin-bottom: 14px;
          }
          .chip {
            background: #1d222d;
            border: 1px solid #303746;
            color: #d1d5db;
            padding: 3px 10px;
            border-radius: 6px;
            font-size: 0.78rem;
          }
          .strip-header {
            font-size: 1.02rem;
            font-weight: 600;
            margin: 14px 0 8px 0;
            color: #e5e7eb;
          }
          .card-box {
            background: #141820;
            border: 1px solid #262c38;
            border-radius: 8px;
            padding: 10px;
            margin-bottom: 12px;
          }
          .card-active {
            border: 2px solid #ef4444 !important;
            box-shadow: 0 0 0 1px rgba(239, 68, 68, 0.35);
          }
          .card-title {
            font-weight: 600;
            font-size: 0.92rem;
            color: #f3f4f6;
            margin-top: 6px;
          }
          .card-sub {
            color: #9ca3af;
            font-size: 0.78rem;
          }
          .sync-panel {
            background: #141820;
            border: 1px solid #2b3240;
            border-radius: 10px;
            padding: 14px;
            height: 100%;
          }
          .sync-badge {
            display: inline-block;
            background: #ef4444;
            color: #ffffff;
            font-size: 0.72rem;
            font-weight: 700;
            padding: 2px 8px;
            border-radius: 999px;
            margin-bottom: 8px;
          }
          /* Uniform 16:9 image sizing for storyboard strip & gallery cards */
          .fixed-16x9 img {
            width: 100% !important;
            aspect-ratio: 16 / 9 !important;
            object-fit: cover !important;
            border-radius: 6px;
            display: block;
          }
          .placeholder-16x9 {
            aspect-ratio: 16 / 9;
            width: 100%;
            background: #191e28;
            border: 1px dashed #374151;
            border-radius: 6px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #9ca3af;
            font-size: 0.82rem;
            text-align: center;
            padding: 8px;
          }
          .creator-card {
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 8px 0 14px 0;
            border-bottom: 1px solid #262c38;
            margin-bottom: 14px;
          }
          .creator-avatar {
            width: 48px;
            height: 48px;
            border-radius: 999px;
            background: #232a38;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            color: #f9fafb;
            border: 1px solid #3b4456;
          }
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
    return {
        "groups": sorted(groups),
        "objects": sorted(objs),
        "environments": sorted(envs),
    }


def validate_timeline(assets: list[dict[str, Any]]) -> list[str]:
    warnings: list[str] = []
    sbs = sorted(
        [a for a in assets if a.get("type") == "storyboard"],
        key=lambda x: (float(x.get("start_sec", 0)), float(x.get("end_sec", 0))),
    )
    for i, sb in enumerate(sbs):
        s, e = float(sb.get("start_sec", 0)), float(sb.get("end_sec", 0))
        title = sb.get("title") or sb.get("id")
        if s >= e:
            warnings.append(f"[{title}] 시작({sec_to_hms(s)})이 종료({sec_to_hms(e)})보다 크거나 같습니다.")
        if i > 0:
            prev = sbs[i - 1]
            pe = float(prev.get("end_sec", 0))
            if s < pe:
                warnings.append(f"[{prev.get('title')}]과 [{title}] 구간이 {pe - s:.1f}s 겹칩니다.")
            elif s > pe:
                warnings.append(f"[{prev.get('title')}]과 [{title}] 사이에 {s - pe:.1f}s 빈 구간이 있습니다.")
    return warnings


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


def render_live_sync_video(
    project: dict[str, Any],
    play_p: Path | None,
    stream_url: str,
    storyboards: list[dict[str, Any]],
    cur_sec: float,
    state_key: str,
) -> float:
    """
    Renders a left/right split:
      - Left: HTML5 video player (with timeupdate polling via components.html when local/URL available)
      - Right: Synchronized storyboard panel updated to current video time
    """
    left_col, right_col = st.columns([1.45, 1.0], gap="large")

    sb_payload = [
        {
            "id": sb.get("id", ""),
            "title": sb.get("title", ""),
            "start_sec": float(sb.get("start_sec", 0.0)),
            "end_sec": float(sb.get("end_sec", 0.0)),
            "group": sb.get("storyboard_group", ""),
            "notes": sb.get("notes", ""),
        }
        for sb in storyboards
    ]

    with left_col:
        if play_p and play_p.suffix.lower() in VIDEO_EXTS:
            # Streamlit st.video provides reliable local streaming even for 3GB+ files
            st.video(str(play_p), start_time=int(cur_sec))
            st.caption(f"로컬 재생 소스: `{play_p.name}` ({format_size(play_p)})")
        elif stream_url:
            embed_html = f"""
            <div style="width:100%;background:#090b0f;border-radius:10px;overflow:hidden;border:1px solid #262c38;">
              <video id="syncVid" src="{stream_url}" controls preload="metadata"
                     style="width:100%;aspect-ratio:16/9;display:block;background:#000;"></video>
            </div>
            <script>
              const vid = document.getElementById("syncVid");
              const cuts = {json.dumps(sb_payload, ensure_ascii=False)};
              const box = document.createElement("div");
              box.style.cssText = "margin-top:8px;padding:8px 12px;background:#141820;border:1px solid #2b3240;border-radius:8px;color:#e5e7eb;font-size:13px;";
              document.body.appendChild(box);
              function fmt(sec) {{
                const s = Math.max(0, Math.floor(sec));
                const h = String(Math.floor(s / 3600)).padStart(2, "0");
                const m = String(Math.floor((s % 3600) / 60)).padStart(2, "0");
                const r = String(s % 60).padStart(2, "0");
                return `${{h}}:${{m}}:${{r}}`;
              }}
              function updateCut() {{
                const t = vid.currentTime || 0;
                const hit = cuts.find(c => t >= c.start_sec && t < c.end_sec) || null;
                box.innerHTML = hit
                  ? `<b>실시간 싱크 (${{fmt(t)}})</b>: ${{hit.title}} <span style="color:#9ca3af;">(${{fmt(hit.start_sec)}} ~ ${{fmt(hit.end_sec)}})</span>`
                  : `<b>실시간 싱크 (${{fmt(t)}})</b>: 연결된 콘티 없음`;
              }}
              if (vid) {{
                vid.addEventListener("loadedmetadata", () => {{
                  if ({cur_sec} > 0 && Math.abs(vid.currentTime - {cur_sec}) > 0.7) {{
                    vid.currentTime = {cur_sec};
                  }}
                  updateCut();
                }});
                vid.addEventListener("timeupdate", updateCut);
              }}
            </script>
            """
            components.html(embed_html, height=495)
        else:
            st.markdown(
                "<div class='placeholder-16x9' style='min-height:320px;'>"
                "16:9 영상 미등록 · 관리자 모드에서 로컬 경로 지정 또는 스트리밍 URL/업로드 가능</div>",
                unsafe_allow_html=True,
            )

    active_sb = None
    for sb in storyboards:
        if float(sb.get("start_sec", 0)) <= cur_sec < float(sb.get("end_sec", 0)):
            active_sb = sb
            break
    if active_sb is None and storyboards and cur_sec >= float(storyboards[-1].get("end_sec", 0)):
        active_sb = storyboards[-1]

    with right_col:
        st.markdown("<div class='sync-panel'>", unsafe_allow_html=True)
        st.markdown("<span class='sync-badge'>SYNCED STORYBOARD</span>", unsafe_allow_html=True)
        if active_sb:
            render_uniform_image(active_sb, active=True)
            st.markdown(f"### {active_sb.get('title', '제목 없음')}")
            s_tc = format_tc(float(active_sb.get("start_sec", 0)))
            e_tc = format_tc(float(active_sb.get("end_sec", 0)))
            st.caption(f"구간: {s_tc} ~ {e_tc} · 그룹: {active_sb.get('storyboard_group') or '-'}")
            if active_sb.get("notes"):
                st.write(active_sb["notes"])
            objs = active_sb.get("objects") or []
            envs = active_sb.get("environments") or []
            if objs or envs:
                st.caption(f"오브젝트: {', '.join(objs) or '-'} | 환경: {', '.join(envs) or '-'}")
        else:
            st.markdown("<div class='placeholder-16x9'>현재 시점에 매칭되는 콘티가 없습니다.</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    return cur_sec


def render_portfolio_view(data: dict[str, Any]) -> None:
    projects = data.get("projects", [])
    if not projects:
        st.info("등록된 프로젝트가 없습니다. 사이드바의 [관리자 모드]에서 프로젝트를 추가하세요.")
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
        st.caption(creator.get("bio", ""))

        st.markdown("### 필터 및 탐색 (Filters)")
        proj_labels = [p.get("title", p["id"]) for p in projects]
        selected_proj_idx = st.selectbox(
            "프로젝트 (Project)",
            range(len(projects)),
            format_func=lambda i: proj_labels[i],
        )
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
    cur_sec = float(st.session_state[state_key])

    # Left: Video / Right: Synchronized Storyboard
    cur_sec = render_live_sync_video(
        project=project,
        play_p=play_p,
        stream_url=stream_url,
        storyboards=filtered_sbs,
        cur_sec=cur_sec,
        state_key=state_key,
    )

    # Sync scrubber & step controls
    c1, c2, c3, c4 = st.columns([1.2, 1.2, 6.2, 1.8])
    with c1:
        if st.button("◀ 이전 컷", use_container_width=True):
            prevs = [s for s in filtered_sbs if float(s.get("start_sec", 0)) < cur_sec - 0.5]
            st.session_state[state_key] = float(prevs[-1].get("start_sec", 0)) if prevs else 0.0
            st.rerun()
    with c2:
        if st.button("다음 컷 ▶", use_container_width=True):
            nexts = [s for s in filtered_sbs if float(s.get("start_sec", 0)) > cur_sec + 0.5]
            if nexts:
                st.session_state[state_key] = float(nexts[0].get("start_sec", 0))
                st.rerun()
    with c3:
        scrub = st.slider(
            "타임코드 동기화 (초)",
            0.0,
            max(duration, 1.0),
            min(cur_sec, max(duration, 1.0)),
            step=0.5,
            label_visibility="collapsed",
        )
        if scrub != cur_sec:
            st.session_state[state_key] = float(scrub)
            cur_sec = float(scrub)
    with c4:
        st.markdown(
            f"<div style='text-align:right;font-family:monospace;padding-top:6px;'>"
            f"{format_tc(cur_sec)} / {format_tc(duration)}</div>",
            unsafe_allow_html=True,
        )

    # Uniform-sized Storyboard strip under video
    st.markdown("<div class='strip-header'>스토리보드 동기화 스트립 (Synchronized Storyboard Strip)</div>", unsafe_allow_html=True)
    active_sb = None
    for sb in filtered_sbs:
        if float(sb.get("start_sec", 0)) <= cur_sec < float(sb.get("end_sec", 0)):
            active_sb = sb
            break
    if active_sb is None and filtered_sbs and cur_sec >= float(filtered_sbs[-1].get("end_sec", 0)):
        active_sb = filtered_sbs[-1]

    if filtered_sbs:
        strip_cols = st.columns(min(len(filtered_sbs), 6))
        for idx, sb in enumerate(filtered_sbs[:6]):
            is_act = active_sb is not None and sb.get("id") == active_sb.get("id")
            with strip_cols[idx % len(strip_cols)]:
                cls = "card-box card-active" if is_act else "card-box"
                st.markdown(f"<div class='{cls}'>", unsafe_allow_html=True)
                render_uniform_image(sb, active=is_act)
                st.markdown(f"<div class='card-sub'>{sb.get('title', '')}</div>", unsafe_allow_html=True)
                st.markdown("</div>", unsafe_allow_html=True)
                btn_lbl = "▶ 싱크 중" if is_act else f"{format_tc(float(sb.get('start_sec', 0)))} 이동"
                if st.button(btn_lbl, key=f"strip_{project['id']}_{sb.get('id')}_{idx}", use_container_width=True):
                    st.session_state[state_key] = float(sb.get("start_sec", 0))
                    st.rerun()
    else:
        st.caption("선택된 스토리보드 그룹에 해당하는 컷이 없습니다.")

    # Only Objects & Screenshots tabs (per user request)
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
    st.subheader("관리자 모드 — 로컬 경로 지정 / 대용량 업로드(3GB+) / 콘티 타임라인")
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

    t_vid, t_asset, t_tl, t_proj = st.tabs([
        "영상 등록 (경로 지정 / 스트리밍 URL / 업로드)",
        "콘티·오브젝트·스크린샷 추가",
        "영상-콘티 타임라인 편집",
        "새 프로젝트 생성",
    ])

    with t_vid:
        vid = project.setdefault("video", {})
        with st.form("video_config_form"):
            master_path = st.text_input("원본 영상 로컬 경로", value=vid.get("master_path", ""))
            proxy_path = st.text_input("웹 재생용 경량 프록시 로컬 경로 (선택)", value=vid.get("proxy_path", ""))
            stream_url = st.text_input("실시간 타임코드 싱크용 스트리밍 URL (선택, 예: https://.../video.mp4)", value=vid.get("stream_url", ""))
            duration_sec = render_hms_inputs("영상 길이", float(vid.get("duration_sec", 85.0)), f"vid_dur_{project['id']}")
            uploaded_vid = st.file_uploader(
                "또는 영상 파일 직접 업로드 (스트리밍 저장)",
                type=["mp4", "mov", "m4v", "webm", "mkv"],
                accept_multiple_files=False,
            )
            save_as_proxy = st.checkbox("업로드한 파일을 재생용 프록시로 연결", value=True)
            if st.form_submit_button("영상 설정 저장"):
                if uploaded_vid is not None:
                    saved = save_uploaded_stream(project["id"], "videos", uploaded_vid)
                    rel = str(saved.relative_to(BASE_DIR)).replace("\\", "/")
                    if save_as_proxy:
                        proxy_path = rel
                    else:
                        master_path = rel
                vid["master_path"] = master_path.strip()
                vid["proxy_path"] = proxy_path.strip()
                vid["stream_url"] = stream_url.strip()
                vid["duration_sec"] = float(duration_sec)
                save_data(data)
                st.success("영상 정보가 저장되었습니다.")
                st.rerun()

    with t_asset:
        with st.form("add_asset_form"):
            atype = st.selectbox("자산 유형", list(ASSET_TYPES))
            title = st.text_input("제목")
            local_img = st.text_input("기존 로컬 이미지 경로 (선택)")
            uploads = st.file_uploader("이미지/콘티 업로드", type=["png", "jpg", "jpeg", "webp"], accept_multiple_files=True)
            group = st.text_input("콘티 그룹")
            start_s = hms_to_sec(st.text_input("시작 (HH:MM:SS)", value="00:00:00"), 0.0)
            end_s = hms_to_sec(st.text_input("종료 (HH:MM:SS)", value="00:00:10"), 10.0)
            objs = st.text_input("오브젝트 태그 (쉼표 구분)")
            envs = st.text_input("환경 태그 (쉼표 구분)")
            notes = st.text_input("메모/캡션")
            if st.form_submit_button("자산 등록"):
                assets = project.setdefault("assets", [])
                obj_list = [x.strip() for x in objs.split(",") if x.strip()]
                env_list = [x.strip() for x in envs.split(",") if x.strip()]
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
                            "end_sec": float(end_s),
                            "order": len(assets) + 1,
                            "storyboard_group": group.strip(),
                            "objects": obj_list,
                            "environments": env_list,
                            "notes": notes.strip(),
                        })
                else:
                    src = resolve_local_path(local_img)
                    thumb = make_thumbnail(src, f"{project['id']}_{uuid.uuid4().hex[:6]}") if src else ""
                    assets.append({
                        "id": f"{atype[:3]}-{uuid.uuid4().hex[:6]}",
                        "type": atype,
                        "title": title.strip() or "제목 없음",
                        "file_path": local_img.strip(),
                        "thumb_path": thumb,
                        "start_sec": float(start_s),
                        "end_sec": float(end_s),
                        "order": len(assets) + 1,
                        "storyboard_group": group.strip(),
                        "objects": obj_list,
                        "environments": env_list,
                        "notes": notes.strip(),
                    })
                save_data(data)
                st.success("자산이 등록되었습니다.")
                st.rerun()

    with t_tl:
        for w in validate_timeline(project.get("assets", [])):
            st.warning(w)
        sbs = [a for a in project.get("assets", []) if a.get("type") == "storyboard"]
        if sbs:
            with st.form("tl_edit_form"):
                for sb in sbs:
                    st.markdown(f"**{sb.get('title')}**")
                    c1, c2, c3, c4 = st.columns([2, 2, 1, 3])
                    sb["start_sec"] = hms_to_sec(
                        c1.text_input("시작 (HH:MM:SS)", value=sec_to_hms(float(sb.get("start_sec", 0.0))), key=f"tl_s_{sb['id']}"),
                        float(sb.get("start_sec", 0.0)),
                    )
                    sb["end_sec"] = hms_to_sec(
                        c2.text_input("종료 (HH:MM:SS)", value=sec_to_hms(float(sb.get("end_sec", 0.0))), key=f"tl_e_{sb['id']}"),
                        float(sb.get("end_sec", 0.0)),
                    )
                    sb["order"] = c3.number_input("순서", 1, 9999, int(sb.get("order", 1)), step=1, key=f"tl_o_{sb['id']}")
                    sb["storyboard_group"] = c4.text_input("그룹", str(sb.get("storyboard_group", "")), key=f"tl_g_{sb['id']}")
                if st.form_submit_button("타임라인 저장"):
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
