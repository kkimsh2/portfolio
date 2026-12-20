from __future__ import annotations

import uuid
from typing import Any

import streamlit as st

from storage import (
    ALLOWED_ASSET_TYPES,
    collect_facets,
    is_default_password_active,
    save_portfolio,
    save_uploaded_asset,
    slugify,
    validate_storyboard_timeline,
    verify_admin_password,
)


def render_admin_mode(data: dict[str, Any]) -> None:
    st.subheader("관리자 모드 (Admin Mode)")

    if not st.session_state.get("is_admin", False):
        if is_default_password_active():
            st.warning("로컬 기본 비밀번호는 `admin`입니다. 배포 시 `ADMIN_PASSWORD_HASH`를 설정하세요.")
        with st.form("admin_login_form"):
            pw = st.text_input("관리자 비밀번호", type="password")
            if st.form_submit_button("로그인"):
                if verify_admin_password(pw):
                    st.session_state["is_admin"] = True
                    st.rerun()
                else:
                    st.error("비밀번호가 올바르지 않습니다.")
        return

    top_l, top_r = st.columns([6, 1])
    with top_l:
        st.success("관리자 인증 완료 — 저장 시 `data/portfolio.json` 갱신 및 백업 자동 생성")
    with top_r:
        if st.button("로그아웃", use_container_width=True):
            st.session_state["is_admin"] = False
            st.rerun()

    projects = data.get("projects", [])
    facets = collect_facets(data)

    tab_proj, tab_upload, tab_timeline, tab_manage = st.tabs([
        "프로젝트 생성/수정",
        "자산 업로드",
        "영상-콘티 타임라인 편집",
        "기존 자산 편집/삭제",
    ])

    with tab_proj:
        with st.form("create_project_form"):
            title = st.text_input("프로젝트 제목")
            year = st.number_input("연도", min_value=1990, max_value=2100, value=2026)
            summary = st.text_area("요약 설명")
            duration_sec = st.number_input("영상 길이(초)", min_value=1, max_value=36000, value=60)
            video_file = st.file_uploader("대표 영상 (MP4/MOV, 선택)", type=["mp4", "mov", "webm"])
            if st.form_submit_button("프로젝트 추가"):
                if not title.strip():
                    st.error("제목을 입력하세요.")
                else:
                    pid = slugify(title)
                    if pid in {p["id"] for p in projects}:
                        pid = f"{pid}-{uuid.uuid4().hex[:4]}"
                    vid_rel = save_uploaded_asset(pid, "video", video_file) if video_file else ""
                    projects.append({
                        "id": pid,
                        "title": title.strip(),
                        "summary": summary.strip(),
                        "year": int(year),
                        "video": {"file": vid_rel, "duration_sec": int(duration_sec)},
                        "assets": [],
                    })
                    save_portfolio(data)
                    st.success("프로젝트가 생성되었습니다.")
                    st.rerun()

    with tab_upload:
        if not projects:
            st.info("먼저 프로젝트를 생성하세요.")
        else:
            proj_map = {f"{p['title']} ({p['id']})": p for p in projects}
            proj = proj_map[st.selectbox("대상 프로젝트", list(proj_map.keys()), key="upload_proj_sel")]
            with st.form("upload_asset_form"):
                asset_type = st.selectbox("자산 타입", list(ALLOWED_ASSET_TYPES))
                files = st.file_uploader("파일 업로드", type=["png", "jpg", "jpeg", "webp", "mp4", "mov"], accept_multiple_files=True)
                base_title = st.text_input("제목")
                sb_group = st.text_input("콘티 그룹")
                start_sec = st.number_input("시작(초)", min_value=0.0, step=0.5, value=0.0)
                end_sec = st.number_input("종료(초)", min_value=0.0, step=0.5, value=10.0)
                objs_existing = st.multiselect("오브젝트 태그", facets["objects"])
                objs_new = st.text_input("새 오브젝트 태그 (쉼표 구분)")
                envs_existing = st.multiselect("환경 태그", facets["environments"])
                envs_new = st.text_input("새 환경 태그 (쉼표 구분)")
                notes = st.text_area("메모")
                if st.form_submit_button("자산 등록"):
                    if not files:
                        st.error("파일을 선택하세요.")
                    else:
                        objects = list(dict.fromkeys(objs_existing + [t.strip() for t in objs_new.split(",") if t.strip()]))
                        environments = list(dict.fromkeys(envs_existing + [t.strip() for t in envs_new.split(",") if t.strip()]))
                        assets = proj.setdefault("assets", [])
                        next_order = len(assets) + 1
                        for idx, f in enumerate(files):
                            rel_path = save_uploaded_asset(proj["id"], asset_type, f)
                            title_val = base_title.strip() or f.name
                            if len(files) > 1 and base_title.strip():
                                title_val = f"{base_title.strip()} #{idx+1}"
                            assets.append({
                                "id": f"{asset_type[:3]}-{uuid.uuid4().hex[:6]}",
                                "type": asset_type,
                                "title": title_val,
                                "file": rel_path,
                                "start_sec": float(start_sec),
                                "end_sec": float(end_sec),
                                "order": next_order + idx,
                                "storyboard_group": sb_group.strip(),
                                "objects": objects,
                                "environments": environments,
                                "notes": notes.strip(),
                            })
                        save_portfolio(data)
                        st.success(f"{len(files)}개 자산 등록 완료")
                        st.rerun()

    with tab_timeline:
        if projects:
            proj_map = {f"{p['title']} ({p['id']})": p for p in projects}
            proj = proj_map[st.selectbox("타임라인 편집 프로젝트", list(proj_map.keys()), key="tl_proj_sel")]
            assets = proj.get("assets", [])
            for w in validate_storyboard_timeline(assets):
                st.warning(w)
            storyboards = sorted([a for a in assets if a.get("type") == "storyboard"], key=lambda x: (float(x.get("start_sec", 0)), int(x.get("order", 999))))
            if storyboards:
                with st.form("timeline_editor_form"):
                    for sb in storyboards:
                        st.markdown(f"**{sb.get('title')}**")
                        c1, c2, c3, c4 = st.columns([2, 2, 2, 3])
                        sb["start_sec"] = c1.number_input("시작(s)", min_value=0.0, step=0.5, value=float(sb.get("start_sec", 0.0)), key=f"tl_s_{sb['id']}")
                        sb["end_sec"] = c2.number_input("종료(s)", min_value=0.0, step=0.5, value=float(sb.get("end_sec", 0.0)), key=f"tl_e_{sb['id']}")
                        sb["order"] = c3.number_input("순서", min_value=1, step=1, value=int(sb.get("order", 1)), key=f"tl_o_{sb['id']}")
                        sb["storyboard_group"] = c4.text_input("그룹", value=str(sb.get("storyboard_group", "")), key=f"tl_g_{sb['id']}")
                    if st.form_submit_button("타임라인 저장"):
                        save_portfolio(data)
                        st.success("저장되었습니다.")
                        st.rerun()

    with tab_manage:
        if projects:
            proj_map = {f"{p['title']} ({p['id']})": p for p in projects}
            proj = proj_map[st.selectbox("프로젝트 선택", list(proj_map.keys()), key="mg_proj_sel")]
            assets = proj.get("assets", [])
            if assets:
                asset_map = {f"[{a.get('type')}] {a.get('title')}": a for a in assets}
                asset = asset_map[st.selectbox("자산 선택", list(asset_map.keys()), key="mg_asset_sel")]
                with st.form("edit_asset_form"):
                    a_title = st.text_input("제목", value=asset.get("title", ""))
                    a_group = st.text_input("콘티 그룹", value=asset.get("storyboard_group", ""))
                    a_objs = st.text_input("오브젝트 태그", value=", ".join(asset.get("objects") or []))
                    a_envs = st.text_input("환경 태그", value=", ".join(asset.get("environments") or []))
                    a_notes = st.text_area("메모", value=asset.get("notes", ""))
                    col1, col2 = st.columns(2)
                    if col1.form_submit_button("자산 저장"):
                        asset["title"] = a_title.strip()
                        asset["storyboard_group"] = a_group.strip()
                        asset["objects"] = [t.strip() for t in a_objs.split(",") if t.strip()]
                        asset["environments"] = [t.strip() for t in a_envs.split(",") if t.strip()]
                        asset["notes"] = a_notes.strip()
                        save_portfolio(data)
                        st.success("수정되었습니다.")
                        st.rerun()
                    if col2.form_submit_button("자산 삭제"):
                        proj["assets"] = [a for a in assets if a["id"] != asset["id"]]
                        save_portfolio(data)
                        st.success("삭제되었습니다.")
                        st.rerun()
