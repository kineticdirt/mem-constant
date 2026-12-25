"""Compatibility re-export. Canonical implementation lives in mem_constant.profiles."""

from __future__ import annotations

from mem_constant.profiles import (  # noqa: F401
    PROFILE_NAMES,
    apply_profile,
    expand_env,
    list_profiles,
    load_profile_text,
    profile_path,
    profiles_dir,
)
