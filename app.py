from __future__ import annotations

from typing import Any

import streamlit as st

from admin_ui import render_admin_mode
from storage import collect_facets, load_portfolio, resolve_asset_path
from sync_player import render_sync_player

st.set_page_config(page_title="영상 & 일러스트 포트폴리오", page_icon="🎬", layout="wide")


def _render_asset_grid(items: list[dict[str, Any]], cols_count: int = 3) -> None:
    if not items:
        st.info("조건에 맞는 작업물이 없습니다.")
        return
    cols = st.columns(cols_count)
    for idx, item in enumerate(items):
        with cols[idx % cols_count]:
            path = resolve_asset_path(item.get("file", ""))
            if item.get("type") == "video" and path:
                st.video(str(path))
            elif path:
                st.image(str(path), use_container_width=True)
            else:
                st.caption("파일 미등록")
            st.markdown(f"**{item.get('title', '제목 없음')}**")
            st.caption(f"{item.get('_project_title', '')} · {item.get('type', '')}")
            objs = item.get("objects") or []
            envs = item.get("environments") or []
            if objs or envs:
                st.caption(f"오브젝트: {', '.join(objs) or '-'} | 환경: {', '.join(envs) or '-'}")


def main() -> None:
    data = load_portfolio()
    projects = data.get("projects", [])
    facets = collect_facets(data)

    st.title("영상 & 일러스트 포트폴리오")
    mode = st.radio("모드 선택", ["포트폴리오 보기", "아카이브 탐색", "관리자 모드"], horizontal=True, label_visibility="collapsed")

    if mode == "관리자 모드":
        render_admin_mode(data)
        return

    if not projects:
        st.info("등록된 프로젝트가 없습니다. 관리자 모드에서 추가하세요.")
        return

    if mode == "포트폴리오 보기":
        proj_labels = [f"{p['title']} ({p.get('year', '')})" for p in projects]
        selected_idx = st.selectbox("프로젝트 선택", range(len(projects)), format_func=lambda i: proj_labels[i])
        project = projects[selected_idx]
        st.caption(project.get("summary", ""))
        render_sync_player(project, key_prefix="view")
        st.divider()
        assets = [dict(a, _project_title=project["title"]) for a in project.get("assets", [])]
        tabs = st.tabs(["전체", "콘티", "오브젝트", "스크린샷", "영상"])
        for tab, t_filter in zip(tabs, [None, "storyboard", "object", "screenshot", "video"]):
            with tab:
                filtered = assets if t_filter is None else [a for a in assets if a.get("type") == t_filter]
                _render_asset_grid(filtered, cols_count=3)
    else:
        f1, f2, f3, f4 = st.columns(4)
        sel_projects = f1.multiselect("프로젝트", [p["title"] for p in projects])
        sel_groups = f2.multiselect("콘티 그룹", facets["storyboard_groups"])
        sel_objects = f3.multiselect("오브젝트", facets["objects"])
        sel_envs = f4.multiselect("환경", facets["environments"])
        keyword = st.text_input("키워드 검색").strip().lower()

        results = []
        for proj in projects:
            if sel_projects and proj["title"] not in sel_projects:
                continue
            for asset in proj.get("assets", []):
                if sel_groups and asset.get("storyboard_group") not in sel_groups:
                    continue
                if sel_objects and not (set(asset.get("objects") or []) & set(sel_objects)):
                    continue
                if sel_envs and not (set(asset.get("environments") or []) & set(sel_envs)):
                    continue
                if keyword and keyword not in f"{asset.get('title','')} {asset.get('notes','')}".lower():
                    continue
                results.append(dict(asset, _project_title=proj["title"]))
        _render_asset_grid(results, cols_count=3)


if __name__ == "__main__":
    main()
