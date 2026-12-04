"""Apply new episode defaults at the render entry point, after scene construction."""

from pathlib import Path
import sys

import bpy
from bpy.app.handlers import persistent

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cinematic import QUALITY_SAMPLES, episode_quality
from render_preflight import event, render_preflight


def install(tier):
    if tier not in QUALITY_SAMPLES:
        raise ValueError(f'Unknown quality tier: {tier}')

    # Episode builders may reset Blender before creating their scene.
    @persistent
    def prepare(scene):
        if applied:
            # Authored scenes may change render settings as they seek a new pose.
            episode_quality(scene, tier)
            return
        settings = episode_quality(scene, tier)
        render_preflight(scene)
        event('episode_quality', **settings)
        applied.append(True)

    applied = []
    bpy.app.handlers.render_init.append(prepare)


if __name__ == '__main__':
    install(sys.argv.pop(sys.argv.index('--') + 1))
