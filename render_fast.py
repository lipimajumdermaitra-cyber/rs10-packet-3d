"""Fast Cycles CPU renderer for GitHub Actions (no GPU).

Renders every `step`-th frame of the selected shot with optimized Cycles CPU
settings (AgX, OpenImageDenoise, reduced bounces) while keeping the exact
realistic geometry, PBR materials, DOF and lighting from art.py.
"""

import bpy
import json
import math
import runpy
import sys
from pathlib import Path
from types import SimpleNamespace
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    root = Path(args[0]).resolve()
    shot_idx = int(args[1])
    step = int(args[2]) if len(args) > 2 else 2
    pct = int(args[3]) if len(args) > 3 else 50
    samples = int(args[4]) if len(args) > 4 else 8

    t = json.loads((root / "timeline.json").read_text(encoding="utf-8"))
    data = next(s for s in t["shots"] if s["index"] == shot_idx)
    shot = SimpleNamespace(**data, style=t["style"], fps=t["fps"])

    stage.shot = shot
    b = stage.setup(t, shot, preview=False)

    b.render.resolution_percentage = pct
    b.cycles.samples = samples
    b.cycles.use_adaptive_sampling = True
    b.cycles.adaptive_threshold = 0.055
    b.cycles.max_bounces = 3
    b.cycles.diffuse_bounces = 1
    b.cycles.glossy_bounces = 2
    b.cycles.transmission_bounces = 0
    b.cycles.volume_bounces = 0
    b.cycles.transparent_max_bounces = 2
    b.cycles.sample_clamp_indirect = 6.0

    api = {
        k: getattr(stage, k)
        for k in "mat surface focus_on solid box cyl oval aim area pose".split()
    }
    api.update(bpy=bpy, cam=b.camera, scene=b, math=math, Vector=Vector, root=root)
    runpy.run_path(str(root / "art.py"), init_globals=api)["build"](shot)

    out = root / "frames_raw"
    out.mkdir(exist_ok=True)

    frames = list(range(shot.lo, shot.hi, step))
    if frames[-1] != shot.hi - 1:
        frames.append(shot.hi - 1)

    print(f"[shot {shot_idx}] rendering {len(frames)} keyframes (step={step}, {pct}%, {samples} spp)")
    for fr in frames:
        b.frame_set(fr)
        b.render.filepath = str(out / f"{fr:06}.png")
        bpy.ops.render.render(write_still=True)

    print(f"[shot {shot_idx}] done!")


if __name__ == "__main__":
    main()
