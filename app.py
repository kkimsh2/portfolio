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
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
MEDIA_DIR = DATA_DIR / "media"
THUMB_DIR = DATA_DIR / "thumbs"
BACKUP_DIR = DATA_DIR / "backups"
PORTFOLIO_PATH = DATA_DIR / "portfolio.json"

ASSET_TYPES = ("storyboard", "object", "screenshot", "video")
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi"}

st.set_page_config(page_title="영상 & 일러스트 갤러리", page_icon="🎬", layout="wide")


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


def seed_data() -> dict[str, Any]:
    return {
        "version": 2,
        "projects": [
            {
                "id": "sample-project",
                "title": "샘플 시네마틱 프로젝트",
                "year": 2026,
                "summary": "3GB 로컬 마스터 영상 경로 연동 및 콘티 싱크 테스트",
                "video": {
                    "master_path": "",
                    "proxy_path": "",
                    "duration_sec": 120.0,
                },
                "assets": [
                    {
                        "id": "sb-1",
                        "type": "storyboard",
                        "title": "컷 01 — 도입부",
                        "file_path": "",
                        "thumb_path": "",
                        "start_sec": 0.0,
                        "end_sec": 30.0,
                        "order": 1,
                        "storyboard_group": "오프닝",
                        "objects": ["캐릭터"],
                        "environments": ["도시 야경"],
                        "notes": "슬로우 팬 인",
                    },
                    {
                        "id": "sb-2",
                        "type": "storyboard",
                        "title": "컷 02 — 메인 시퀀스",
                        "file_path": "",
                        "thumb_path": "",
                        "start_sec": 30.0,
                        "end_sec": 90.0,
                        "order": 2,
                        "storyboard_group": "메인",
                        "objects": ["소품", "차량"],
                        "environments": ["비 오는 거리"],
                        "notes": "카메라 트래킹",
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
    p = Path(raw_path.strip().strip('"'))
    if not p.is_absolute():
        p = BASE_DIR / p
    return p if p.exists() else None


def format_size_gb(path: Path | None) -> str:
    if not path or not path.exists():
        return "미확인"
    gb = path.stat().st_size / (1024**3)
    return f"{gb:.2f} GB" if gb >= 0.1 else f"{path.stat().st_size / (1024**2):.1f} MB"


def make_thumbnail(src_path: Path, cache_key: str) -> str:
    THUMB_DIR.mkdir(parents=True, exist_ok=True)
    out_path = THUMB_DIR / f"{cache_key}.jpg"
    if out_path.exists():
        return str(out_path.relative_to(BASE_DIR)).replace("\\", "/")
    if src_path.suffix.lower() in IMAGE_EXTS:
        with Image.open(src_path) as img:
            rgb = img.convert("RGB")
            rgb.thumbnail((640, 360))
            rgb.save(out_path, "JPEG", quality=82)
        return str(out_path.relative_to(BASE_DIR)).replace("\\", "/")
    return ""


def save_uploaded_image(project_id: str, asset_type: str, uploaded: Any) -> tuple[str, str]:
    target_dir = MEDIA_DIR / slugify(project_id) / asset_type
    target_dir.mkdir(parents=True, exist_ok=True)
    fname = safe_filename(uploaded.name)
    out = target_dir / fname
    if out.exists():
        out = target_dir / f"{out.stem}_{uuid.uuid4().hex[:6]}{out.suffix}"
    out.write_bytes(uploaded.getbuffer())
    rel = str(out.relative_to(BASE_DIR)).replace("\\", "/")
    thumb_rel = make_thumbnail(out, f"{slugify(project_id)}_{out.stem}_{uuid.uuid4().hex[:6]}")
    return rel, thumb_rel


def collect_facets(data: dict[str, Any]) -> dict[str, list[str]]:
    groups, objs, envs = set(), set(), set()
    for p in data.get("projects", []):
        for a in p.get("assets", []):
            if (a.get("storyboard_group") or "").strip():
                groups.add(a["storyboard_group"].strip())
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
            warnings.append(f"[{title}] 시작({s}s)이 종료({e}s)보다 크거나 같습니다.")
        if i > 0:
            prev = sbs[i - 1]
            pe = float(prev.get("end_sec", 0))
            if s < pe:
                warnings.append(f"[{prev.get('title')}]과 [{title}] 구간이 {pe - s:.1f}s 겹칩니다.")
            elif s > pe:
                warnings.append(f"[{prev.get('title')}]과 [{title}] 사이에 {s - pe:.1f}s 빈 구간이 있습니다.")
    return warnings


def render_gallery_grid(items: list[dict[str, Any]], on_open: Any = None) -> None:
    if not items:
        st.info("조건에 맞는 작업물이 없습니다.")
        return
    cols = st.columns(3)
    for idx, item in enumerate(items):
        with cols[idx % 3]:
            thumb = resolve_local_path(item.get("thumb_path", "")) or resolve_local_path(item.get("file_path", ""))
            if thumb and thumb.suffix.lower() in IMAGE_EXTS:
                st.image(str(thumb), use_container_width=True)
            else:
                st.markdown(
                    "<div style='height:180px;display:flex;align-items:center;justify-content:center;"
                    "background:#151821;border:1px solid #2b3040;border-radius:8px;color:#9aa4b2;'>"
                    "미리보기 미등록</div>",
                    unsafe_allow_html=True,
                )
            st.markdown(f"**{item.get('title', '제목 없음')}**")
            meta = [item.get("_project_title", ""), item.get("type", "")]
            if item.get("type") == "storyboard":
                meta.append(f"{item.get('start_sec', 0)}s ~ {item.get('end_sec', 0)}s")
            st.caption(" · ".join([m for m in meta if m]))
            objs = item.get("objects") or []
            envs = item.get("environments") or []
            if objs or envs:
                st.caption(f"오브젝트: {', '.join(objs) or '-'} | 환경: {', '.join(envs) or '-'}")
            if on_open and item.get("_project_idx") is not None:
                label = "콘티 시점으로 보기" if item.get("type") == "storyboard" else "프로젝트 상세 보기"
                if st.button(label, key=f"open_{idx}_{item.get('id')}", use_container_width=True):
                    seek = float(item.get("start_sec", 0.0)) if item.get("type") == "storyboard" else None
                    on_open(int(item["_project_idx"]), seek)


def render_project_detail(project: dict[str, Any], proj_idx: int) -> None:
    vid = project.get("video") or {}
    master_p = resolve_local_path(vid.get("master_path", ""))
    proxy_p = resolve_local_path(vid.get("proxy_path", ""))
    play_p = proxy_p or master_p
    duration = float(vid.get("duration_sec") or 120.0)

    state_key = f"sec_{project['id']}"
    if state_key not in st.session_state:
        st.session_state[state_key] = 0.0
    cur_sec = float(st.session_state[state_key])

    sbs = sorted(
        [a for a in project.get("assets", []) if a.get("type") == "storyboard"],
        key=lambda x: (float(x.get("start_sec", 0)), int(x.get("order", 999))),
    )

    st.caption(project.get("summary", ""))
    m1, m2, m3 = st.columns(3)
    m1.caption(f"원본(3GB) 경로: `{vid.get('master_path') or '미등록'}` ({format_size_gb(master_p)})")
    m2.caption(f"재생용 프록시: `{vid.get('proxy_path') or '원본 사용'}` ({format_size_gb(proxy_p)})")
    m3.caption(f"현재 타임코드: `{cur_sec:.1f}s / {duration:.0f}s`")

    c_prev, c_next, c_slider = st.columns([1, 1, 6])
    with c_prev:
        if st.button("이전 콘티", use_container_width=True):
            prevs = [s for s in sbs if float(s.get("start_sec", 0)) < cur_sec - 0.5]
            st.session_state[state_key] = float(prevs[-1].get("start_sec", 0)) if prevs else 0.0
            st.rerun()
    with c_next:
        if st.button("다음 콘티", use_container_width=True):
            nexts = [s for s in sbs if float(s.get("start_sec", 0)) > cur_sec + 0.5]
            if nexts:
                st.session_state[state_key] = float(nexts[0].get("start_sec", 0))
                st.rerun()
    with c_slider:
        scrub = st.slider("타임코드 동기화 (초)", 0.0, max(duration, 1.0), min(cur_sec, max(duration, 1.0)), step=0.5)
        if scrub != cur_sec:
            st.session_state[state_key] = float(scrub)
            cur_sec = float(scrub)

    if play_p and play_p.suffix.lower() in VIDEO_EXTS:
        st.video(str(play_p))
    else:
        st.warning("재생 가능한 로컬 영상 경로가 없습니다. [관리자 모드]에서 경로를 입력하세요.")

    active = None
    for sb in sbs:
        if float(sb.get("start_sec", 0)) <= cur_sec < float(sb.get("end_sec", 0)):
            active = sb
            break
    if active is None and sbs and cur_sec >= float(sbs[-1].get("end_sec", 0)):
        active = sbs[-1]

    st.markdown("#### 동기화 콘티")
    if active:
        left, right = st.columns([1, 2])
        with left:
            img = resolve_local_path(active.get("thumb_path", "")) or resolve_local_path(active.get("file_path", ""))
            if img and img.suffix.lower() in IMAGE_EXTS:
                st.image(str(img), use_container_width=True)
            else:
                st.info("콘티 이미지 미등록")
        with right:
            st.markdown(f"**{active.get('title', '')}**")
            st.caption(f"{active.get('start_sec', 0)}s ~ {active.get('end_sec', 0)}s | 그룹: {active.get('storyboard_group') or '-'}")
            if active.get("notes"):
                st.write(active["notes"])

    if sbs:
        cols = st.columns(min(len(sbs), 5))
        for i, sb in enumerate(sbs):
            with cols[i % len(cols)]:
                img = resolve_local_path(sb.get("thumb_path", "")) or resolve_local_path(sb.get("file_path", ""))
                if img and img.suffix.lower() in IMAGE_EXTS:
                    st.image(str(img), use_container_width=True)
                is_act = active is not None and sb.get("id") == active.get("id")
                lbl = f"▶ {float(sb.get('start_sec', 0)):.0f}s" if is_act else f"{float(sb.get('start_sec', 0)):.0f}s"
                if st.button(lbl, key=f"sb_jump_{proj_idx}_{sb.get('id')}", use_container_width=True):
                    st.session_state[state_key] = float(sb.get("start_sec", 0))
                    st.rerun()

    st.divider()
    assets = [dict(a, _project_title=project["title"], _project_idx=proj_idx) for a in project.get("assets", [])]
    tabs = st.tabs(["전체", "콘티", "오브젝트", "스크린샷", "영상"])
    for tab, t_filter in zip(tabs, [None, "storyboard", "object", "screenshot", "video"]):
        with tab:
            filtered = assets if t_filter is None else [a for a in assets if a.get("type") == t_filter]
            render_gallery_grid(filtered)


def render_admin(data: dict[str, Any]) -> None:
    st.subheader("관리자 모드 (로컬 경로 & 타임라인 편집)")
    if not st.session_state.get("is_admin", False):
        with st.form("login"):
            pw = st.text_input("관리자 비밀번호 (미설정 시 기본값: admin)", type="password")
            if st.form_submit_button("로그인"):
                if verify_admin(pw):
                    st.session_state["is_admin"] = True
                    st.rerun()
                else:
                    st.error("비밀번호가 일치하지 않습니다.")
        return

    if st.button("로그아웃"):
        st.session_state["is_admin"] = False
        st.rerun()

    projects = data.get("projects", [])
    facets = collect_facets(data)
    t1, t2, t3 = st.tabs(["프로젝트 & 3GB 경로 설정", "콘티/자산 추가", "타임라인 편집"])

    with t1:
        with st.form("new_proj"):
            title = st.text_input("프로젝트명")
            year = st.number_input("연도", 1990, 2100, 2026)
            summary = st.text_area("설명")
            master_path = st.text_input("원본 영상 로컬 경로 (예: D:\\Videos\\master.mp4)")
            proxy_path = st.text_input("프록시 영상 로컬 경로 (선택, 예: D:\\Videos\\proxy_1080p.mp4)")
            duration = st.number_input("영상 길이(초)", 1.0, 36000.0, 120.0)
            if st.form_submit_button("프로젝트 추가"):
                if title.strip():
                    pid = slugify(title)
                    if pid in {p["id"] for p in projects}:
                        pid = f"{pid}-{uuid.uuid4().hex[:4]}"
                    projects.append({
                        "id": pid,
                        "title": title.strip(),
                        "year": int(year),
                        "summary": summary.strip(),
                        "video": {
                            "master_path": master_path.strip(),
                            "proxy_path": proxy_path.strip(),
                            "duration_sec": float(duration),
                        },
                        "assets": [],
                    })
                    save_data(data)
                    st.success("추가 완료")
                    st.rerun()

        if projects:
            labels = [f"{p['title']} ({p['id']})" for p in projects]
            idx = st.selectbox("기존 프로젝트 경로 수정", range(len(projects)), format_func=lambda i: labels[i])
            p = projects[idx]
            vid = p.setdefault("video", {})
            with st.form("edit_proj_paths"):
                m_path = st.text_input("원본 경로", value=vid.get("master_path", ""))
                p_path = st.text_input("프록시 경로", value=vid.get("proxy_path", ""))
                dur = st.number_input("길이(초)", 1.0, 36000.0, float(vid.get("duration_sec", 120.0)))
                if st.form_submit_button("경로 저장"):
                    vid["master_path"] = m_path.strip()
                    vid["proxy_path"] = p_path.strip()
                    vid["duration_sec"] = float(dur)
                    save_data(data)
                    st.success("저장 완료")
                    st.rerun()

    with t2:
        if not projects:
            st.info("먼저 프로젝트를 추가하세요.")
        else:
            labels = [f"{p['title']} ({p['id']})" for p in projects]
            p = projects[st.selectbox("대상 프로젝트", range(len(projects)), format_func=lambda i: labels[i], key="add_asset_p")]
            with st.form("add_asset"):
                atype = st.selectbox("유형", list(ASSET_TYPES))
                title = st.text_input("제목")
                local_img_path = st.text_input("기존 로컬 이미지 경로 (선택, 업로드 대신 사용 가능)")
                uploads = st.file_uploader("이미지 업로드 (콘티/오브젝트/스크린샷)", type=["png", "jpg", "jpeg", "webp"], accept_multiple_files=True)
                group = st.text_input("콘티 그룹")
                start_s = st.number_input("시작(초)", 0.0, 36000.0, 0.0, step=0.5)
                end_s = st.number_input("종료(초)", 0.0, 36000.0, 15.0, step=0.5)
                objs = st.text_input("오브젝트 태그 (쉼표 구분)")
                envs = st.text_input("환경 태그 (쉼표 구분)")
                notes = st.text_area("메모")
                if st.form_submit_button("자산 등록"):
                    obj_list = [x.strip() for x in objs.split(",") if x.strip()]
                    env_list = [x.strip() for x in envs.split(",") if x.strip()]
                    assets = p.setdefault("assets", [])
                    if uploads:
                        for i, f in enumerate(uploads):
                            rel, thumb = save_uploaded_image(p["id"], atype, f)
                            assets.append({
                                "id": f"{atype[:3]}-{uuid.uuid4().hex[:6]}",
                                "type": atype,
                                "title": f"{title.strip()} #{i+1}" if title.strip() and len(uploads) > 1 else (title.strip() or f.name),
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
                        src = resolve_local_path(local_img_path)
                        thumb = make_thumbnail(src, f"{p['id']}_{uuid.uuid4().hex[:6]}") if src else ""
                        assets.append({
                            "id": f"{atype[:3]}-{uuid.uuid4().hex[:6]}",
                            "type": atype,
                            "title": title.strip() or "제목 없음",
                            "file_path": local_img_path.strip(),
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
                    st.success("등록 완료")
                    st.rerun()

    with t3:
        if projects:
            labels = [f"{p['title']} ({p['id']})" for p in projects]
            p = projects[st.selectbox("타임라인 프로젝트", range(len(projects)), format_func=lambda i: labels[i], key="tl_p")]
            for w in validate_timeline(p.get("assets", [])):
                st.warning(w)
            sbs = [a for a in p.get("assets", []) if a.get("type") == "storyboard"]
            if sbs:
                with st.form("tl_form"):
                    for sb in sbs:
                        st.markdown(f"**{sb.get('title')}**")
                        c1, c2, c3, c4 = st.columns([2, 2, 1, 3])
                        sb["start_sec"] = c1.number_input("시작", 0.0, 36000.0, float(sb.get("start_sec", 0.0)), step=0.5, key=f"s_{sb['id']}")
                        sb["end_sec"] = c2.number_input("종료", 0.0, 36000.0, float(sb.get("end_sec", 0.0)), step=0.5, key=f"e_{sb['id']}")
                        sb["order"] = c3.number_input("순서", 1, 9999, int(sb.get("order", 1)), step=1, key=f"o_{sb['id']}")
                        sb["storyboard_group"] = c4.text_input("그룹", str(sb.get("storyboard_group", "")), key=f"g_{sb['id']}")
                    if st.form_submit_button("타임라인 저장"):
                        save_data(data)
                        st.success("저장 완료")
                        st.rerun()


def main() -> None:
    data = load_data()
    projects = data.get("projects", [])
    facets = collect_facets(data)

    st.session_state.setdefault("view_mode", "갤러리")
    st.session_state.setdefault("proj_idx", 0)

    st.title("영상 & 일러스트 갤러리")
    modes = ["갤러리", "프로젝트 상세", "관리자 모드"]
    mode = st.radio(
        "모드",
        modes,
        index=modes.index(st.session_state["view_mode"]),
        horizontal=True,
        label_visibility="collapsed",
    )
    st.session_state["view_mode"] = mode

    if mode == "관리자 모드":
        render_admin(data)
        return

    if not projects:
        st.info("프로젝트가 없습니다. 관리자 모드에서 추가하세요.")
        return

    def open_project(idx: int, seek: float | None = None) -> None:
        st.session_state["proj_idx"] = idx
        st.session_state["view_mode"] = "프로젝트 상세"
        if seek is not None and 0 <= idx < len(projects):
            st.session_state[f"sec_{projects[idx]['id']}"] = seek
        st.rerun()

    if mode == "갤러리":
        f1, f2, f3, f4, f5 = st.columns(5)
        sel_p = f1.multiselect("프로젝트", [p["title"] for p in projects])
        sel_g = f2.multiselect("콘티 그룹", facets["groups"])
        sel_o = f3.multiselect("오브젝트", facets["objects"])
        sel_e = f4.multiselect("환경", facets["environments"])
        sel_t = f5.multiselect("유형", list(ASSET_TYPES))
        kw = st.text_input("검색 (제목, 메모)").strip().lower()

        items: list[dict[str, Any]] = []
        for i, p in enumerate(projects):
            if sel_p and p["title"] not in sel_p:
                continue
            for a in p.get("assets", []):
                if sel_t and a.get("type") not in sel_t:
                    continue
                if sel_g and a.get("storyboard_group") not in sel_g:
                    continue
                if sel_o and not (set(a.get("objects") or []) & set(sel_o)):
                    continue
                if sel_e and not (set(a.get("environments") or []) & set(sel_e)):
                    continue
                if kw and kw not in f"{a.get('title','')} {a.get('notes','')}".lower():
                    continue
                items.append(dict(a, _project_title=p["title"], _project_idx=i))
        render_gallery_grid(items, on_open=open_project)
    else:
        labels = [f"{p['title']} ({p.get('year', '')})" for p in projects]
        idx = min(max(int(st.session_state["proj_idx"]), 0), len(projects) - 1)
        idx = st.selectbox("프로젝트 선택", range(len(projects)), index=idx, format_func=lambda i: labels[i])
        st.session_state["proj_idx"] = idx
        render_project_detail(projects[idx], idx)


if __name__ == "__main__":
    main()
