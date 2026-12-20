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

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
ASSETS_DIR = DATA_DIR / "assets"
BACKUPS_DIR = DATA_DIR / "backups"
PORTFOLIO_PATH = DATA_DIR / "portfolio.json"

ALLOWED_ASSET_TYPES = ("storyboard", "object", "screenshot", "video")
TYPE_TO_FOLDER = {
    "storyboard": "storyboards",
    "object": "objects",
    "screenshot": "screenshots",
    "video": "videos",
}


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9-]+", "-", text.strip().lower()).strip("-")
    return slug or f"project-{uuid.uuid4().hex[:6]}"


def safe_filename(filename: str) -> str:
    name = Path(filename).name
    name = re.sub(r"[^A-Za-z0-9._-]", "_", name)
    return name or f"file_{uuid.uuid4().hex[:6]}"


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def verify_admin_password(password: str) -> bool:
    expected_hash = os.environ.get("ADMIN_PASSWORD_HASH", "").strip()
    if not expected_hash:
        try:
            import streamlit as st
            expected_hash = str(st.secrets.get("ADMIN_PASSWORD_HASH", "")).strip()
        except Exception:
            expected_hash = ""
    if not expected_hash:
        return hash_password(password) == hash_password("admin")
    return hash_password(password) == expected_hash


def is_default_password_active() -> bool:
    expected_hash = os.environ.get("ADMIN_PASSWORD_HASH", "").strip()
    if expected_hash:
        return False
    try:
        import streamlit as st
        return not bool(str(st.secrets.get("ADMIN_PASSWORD_HASH", "")).strip())
    except Exception:
        return True


def seed_portfolio() -> dict[str, Any]:
    return {
        "version": 1,
        "projects": [
            {
                "id": "city-journey",
                "title": "도시의 여정 (City Journey)",
                "summary": "16:9 단편 애니메이션, 스토리보드 및 배경/오브젝트 아카이브",
                "year": 2026,
                "video": {"file": "", "duration_sec": 60},
                "assets": [
                    {
                        "id": "sb-01",
                        "type": "storyboard",
                        "title": "오프닝 — 골목 진입",
                        "file": "",
                        "start_sec": 0,
                        "end_sec": 15,
                        "order": 1,
                        "storyboard_group": "오프닝",
                        "objects": ["캐릭터", "네온간판"],
                        "environments": ["도시 야경", "사이버펑크"],
                        "notes": "카메라 트래킹 인, 빗물 반사 강조",
                    },
                    {
                        "id": "sb-02",
                        "type": "storyboard",
                        "title": "시퀀스 02 — 자판기 앞 정지",
                        "file": "",
                        "start_sec": 15,
                        "end_sec": 35,
                        "order": 2,
                        "storyboard_group": "메인 시퀀스",
                        "objects": ["자판기", "캐릭터"],
                        "environments": ["골목길", "우천"],
                        "notes": "미디엄 샷, 조명 대비",
                    },
                    {
                        "id": "sb-03",
                        "type": "storyboard",
                        "title": "엔딩 — 멀어지는 뒷모습",
                        "file": "",
                        "start_sec": 35,
                        "end_sec": 60,
                        "order": 3,
                        "storyboard_group": "엔딩",
                        "objects": ["캐릭터"],
                        "environments": ["도시 야경"],
                        "notes": "페이드 아웃",
                    },
                    {
                        "id": "obj-01",
                        "type": "object",
                        "title": "레트로 자판기 시트",
                        "file": "",
                        "start_sec": 0,
                        "end_sec": 0,
                        "order": 4,
                        "storyboard_group": "",
                        "objects": ["자판기"],
                        "environments": ["골목길"],
                        "notes": "정면/측면 디자인 시트",
                    },
                    {
                        "id": "scr-01",
                        "type": "screenshot",
                        "title": "최종 컬러 그레이딩 컷",
                        "file": "",
                        "start_sec": 20,
                        "end_sec": 25,
                        "order": 5,
                        "storyboard_group": "메인 시퀀스",
                        "objects": ["네온간판", "자판기"],
                        "environments": ["사이버펑크", "우천"],
                        "notes": "4K 프레임 캡처",
                    },
                ],
            }
        ],
    }


def load_portfolio() -> dict[str, Any]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    if not PORTFOLIO_PATH.exists():
        data = seed_portfolio()
        save_portfolio(data, backup=False)
        return data

    try:
        raw = json.loads(PORTFOLIO_PATH.read_text(encoding="utf-8"))
        if not isinstance(raw, dict) or "projects" not in raw:
            return seed_portfolio()
        raw.setdefault("version", 1)
        return raw
    except Exception:
        return seed_portfolio()


def save_portfolio(data: dict[str, Any], backup: bool = True) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)

    if backup and PORTFOLIO_PATH.exists():
        ts = time.strftime("%Y%m%d_%H%M%S")
        shutil.copy2(PORTFOLIO_PATH, BACKUPS_DIR / f"portfolio_{ts}.json")

    tmp_path = PORTFOLIO_PATH.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp_path, PORTFOLIO_PATH)


def save_uploaded_asset(project_id: str, asset_type: str, uploaded_file: Any) -> str:
    folder = TYPE_TO_FOLDER.get(asset_type, "screenshots")
    target_dir = ASSETS_DIR / slugify(project_id) / folder
    target_dir.mkdir(parents=True, exist_ok=True)

    clean_name = safe_filename(uploaded_file.name)
    target_path = target_dir / clean_name
    if target_path.exists():
        target_path = target_dir / f"{target_path.stem}_{uuid.uuid4().hex[:6]}{target_path.suffix}"

    target_path.write_bytes(uploaded_file.getbuffer())
    return str(target_path.relative_to(BASE_DIR)).replace("\\", "/")


def resolve_asset_path(rel_path: str) -> Path | None:
    if not rel_path:
        return None
    candidate = (BASE_DIR / rel_path).resolve()
    try:
        candidate.relative_to(BASE_DIR.resolve())
    except ValueError:
        return None
    return candidate if candidate.exists() else None


def collect_facets(data: dict[str, Any]) -> dict[str, list[str]]:
    groups, objects, environments = set(), set(), set()
    for proj in data.get("projects", []):
        for asset in proj.get("assets", []):
            g = (asset.get("storyboard_group") or "").strip()
            if g:
                groups.add(g)
            for obj in asset.get("objects") or []:
                if str(obj).strip():
                    objects.add(str(obj).strip())
            for env in asset.get("environments") or []:
                if str(env).strip():
                    environments.add(str(env).strip())
    return {
        "storyboard_groups": sorted(groups),
        "objects": sorted(objects),
        "environments": sorted(environments),
    }


def validate_storyboard_timeline(assets: list[dict[str, Any]]) -> list[str]:
    warnings: list[str] = []
    storyboards = [a for a in assets if a.get("type") == "storyboard"]
    storyboards.sort(key=lambda x: (float(x.get("start_sec", 0)), float(x.get("end_sec", 0))))
    for i, sb in enumerate(storyboards):
        start = float(sb.get("start_sec", 0))
        end = float(sb.get("end_sec", 0))
        title = sb.get("title") or sb.get("id") or f"콘티 {i+1}"
        if start >= end:
            warnings.append(f"[{title}] 시작({start}s)이 종료({end}s)보다 크거나 같습니다.")
        if i > 0:
            prev = storyboards[i - 1]
            prev_end = float(prev.get("end_sec", 0))
            prev_title = prev.get("title") or prev.get("id")
            if start < prev_end:
                warnings.append(f"[{prev_title}]과 [{title}] 구간이 {prev_end - start:.1f}s 겹칩니다.")
            elif start > prev_end:
                warnings.append(f"[{prev_title}]과 [{title}] 사이에 {start - prev_end:.1f}s 빈 구간이 있습니다.")
    return warnings
