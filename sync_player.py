from __future__ import annotations

import base64
from pathlib import Path
from typing import Any

import streamlit as st
import streamlit.components.v1 as components

from storage import resolve_asset_path


def _video_data_uri(video_path: Path) -> str | None:
    size_mb = video_path.stat().st_size / (1024 * 1024)
    if size_mb > 120:
        return None
    suffix = video_path.suffix.lower().lstrip(".") or "mp4"
    mime = f"video/{'quicktime' if suffix == 'mov' else suffix}"
    encoded = base64.b64encode(video_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def render_sync_player(project: dict[str, Any], key_prefix: str = "proj") -> float:
    video_info = project.get("video", {}) or {}
    rel_video = video_info.get("file", "")
    duration = float(video_info.get("duration_sec") or 60)
    video_path = resolve_asset_path(rel_video) if rel_video else None

    assets = project.get("assets", []) or []
    storyboards = sorted(
        [a for a in assets if a.get("type") == "storyboard"],
        key=lambda x: (float(x.get("start_sec", 0)), int(x.get("order", 999))),
    )

    state_key = f"{key_prefix}_current_sec_{project['id']}"
    if state_key not in st.session_state:
        st.session_state[state_key] = 0.0
    current_sec = float(st.session_state[state_key])

    c1, c2, c3, c4 = st.columns([1, 1, 5, 2])
    with c1:
        if st.button("이전 컷", key=f"{key_prefix}_prev_{project['id']}", use_container_width=True):
            prev_cuts = [sb for sb in storyboards if float(sb.get("start_sec", 0)) < current_sec - 0.5]
            current_sec = float(prev_cuts[-1].get("start_sec", 0)) if prev_cuts else 0.0
            st.session_state[state_key] = current_sec
            st.rerun()
    with c2:
        if st.button("다음 컷", key=f"{key_prefix}_next_{project['id']}", use_container_width=True):
            next_cuts = [sb for sb in storyboards if float(sb.get("start_sec", 0)) > current_sec + 0.5]
            if next_cuts:
                current_sec = float(next_cuts[0].get("start_sec", 0))
            st.session_state[state_key] = current_sec
            st.rerun()
    with c3:
        max_val = max(float(duration), 1.0)
        scrubbed = st.slider(
            "타임코드 스크러버 (초)",
            min_value=0.0,
            max_value=max_val,
            value=min(current_sec, max_val),
            step=0.5,
            key=f"{key_prefix}_slider_{project['id']}",
        )
        if scrubbed != current_sec:
            current_sec = float(scrubbed)
            st.session_state[state_key] = current_sec
    with c4:
        st.metric("현재 시점", f"{current_sec:.1f}s / {duration:.0f}s")

    if video_path:
        uri = _video_data_uri(video_path)
        if uri:
            html = (
                f'<div style="width:100%;background:#0e1117;border-radius:10px;overflow:hidden;border:1px solid #262730;">'
                f'<video id="portfolio-video" src="{uri}" controls style="width:100%;aspect-ratio:16/9;display:block;background:#000;"></video>'
                f'</div>'
                f'<script>'
                f'const vid = document.getElementById("portfolio-video");'
                f'if (vid) {{ vid.addEventListener("loadedmetadata", () => {{'
                f'const target = {current_sec};'
                f'if (target > 0 && Math.abs(vid.currentTime - target) > 0.6) {{ vid.currentTime = target; }}'
                f'}}); }}'
                f'</script>'
            )
            components.html(html, height=440)
        else:
            st.info("대용량 영상(120MB 초과)이므로 기본 플레이어로 재생합니다.")
            st.video(str(video_path))
    else:
        st.warning("등록된 영상 파일이 없습니다. [관리자 모드]에서 영상을 업로드하거나 스크러버로 콘티를 확인하세요.")

    active_sb = None
    for sb in storyboards:
        if float(sb.get("start_sec", 0)) <= current_sec < float(sb.get("end_sec", 0)):
            active_sb = sb
            break
    if active_sb is None and storyboards and current_sec >= float(storyboards[-1].get("end_sec", 0)):
        active_sb = storyboards[-1]

    st.markdown("#### 영상 흐름 동기화 콘티")
    if not storyboards:
        st.caption("등록된 콘티가 없습니다.")
        return current_sec

    if active_sb:
        a_col1, a_col2 = st.columns([1, 2])
        with a_col1:
            img_path = resolve_asset_path(active_sb.get("file", ""))
            if img_path:
                st.image(str(img_path), use_container_width=True)
            else:
                st.info("콘티 이미지 미등록")
        with a_col2:
            st.markdown(f"**현재 활성 콘티:** {active_sb.get('title', '')}")
            st.caption(
                f"구간: {active_sb.get('start_sec', 0)}s ~ {active_sb.get('end_sec', 0)}s "
                f"| 그룹: {active_sb.get('storyboard_group') or '-'}"
            )
            if active_sb.get("notes"):
                st.write(active_sb["notes"])

    cols = st.columns(min(len(storyboards), 5))
    for idx, sb in enumerate(storyboards):
        col = cols[idx % len(cols)]
        is_active = active_sb is not None and sb.get("id") == active_sb.get("id")
        start = float(sb.get("start_sec", 0))
        end = float(sb.get("end_sec", 0))
        with col:
            img_path = resolve_asset_path(sb.get("file", ""))
            if img_path:
                st.image(str(img_path), use_container_width=True)
            label = f"▶ {start:.0f}-{end:.0f}s" if is_active else f"{start:.0f}-{end:.0f}s"
            if st.button(label, key=f"{key_prefix}_jump_{project['id']}_{sb.get('id')}", use_container_width=True):
                st.session_state[state_key] = start
                st.rerun()

    return current_sec
