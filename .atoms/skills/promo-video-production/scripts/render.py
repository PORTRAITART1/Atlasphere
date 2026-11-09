#!/usr/bin/env python3
"""Render or resume a project promo from stdin JSON inside the Terminal runtime."""
from collections.abc import Awaitable
from pathlib import Path

from metagpt.config2 import Config
from metagpt.tools.remotion_promo_renderer import RemotionPromoRenderer
from metagpt.utils.skill_script import run_skill_script


def execute(request: dict) -> Awaitable[dict]:
    # Terminal already runs in the workspace runtime. Do not dispatch a second
    # remote tool call, which would lose this subprocess's callback context.
    Config.default().mcp.default_server.enabled = False
    renderer = RemotionPromoRenderer(working_dir=str(Path.cwd()))
    # The renderer closes the per-export reporter stored in its receipt.
    return renderer.render(**request)


if __name__ == "__main__":
    raise SystemExit(run_skill_script("promo-video-production", execute))
