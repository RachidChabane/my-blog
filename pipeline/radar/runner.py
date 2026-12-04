"""Radar run driver -- assemble + drive a radar slate (reuses the essay harness).

A thin wrapper over ``pipeline.runner`` (``assemble_slate`` / ``load_slate`` /
``resume_point``). No fallback loop: radar has no thesis-argue stage, and a draft that
cannot pass simply blocks publish (bilingual-or-nothing). The radar config
(``radar_config_from_env``) supplies the radar-private ``runs_root`` / ``template_path``,
so this never touches the essay slate.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..config import PipelineConfig
from ..runner import (
    AssembledSlate,
    ResumePlan,
    SlateDriver,
    SlateResult,
    assemble_slate,
    load_slate,
    resume_point,
)


@dataclass(frozen=True)
class RadarRunResult:
    run_id: str
    slate: AssembledSlate
    result: SlateResult
    plan: ResumePlan


def run(
    run_id: str, config: PipelineConfig, driver: SlateDriver, *, resume: bool = False
) -> RadarRunResult:
    """Assemble (or reload) the radar slate -> drive -> read the resume point."""
    slate = load_slate(run_id, config) if resume else assemble_slate(run_id, config)
    result = driver.run_slate(slate, resume=resume)
    plan = resume_point(slate, config)
    return RadarRunResult(run_id=run_id, slate=slate, result=result, plan=plan)


__all__ = ["RadarRunResult", "run"]
