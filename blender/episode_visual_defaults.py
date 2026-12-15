"""Apply new episode defaults at the render entry point, after scene construction."""

from pathlib import Path
import sys

import bpy
from bpy.app.handlers import persistent

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cinematic import QUALITY_SAMPLES, episode_quality
from render_preflight import event, render_preflight


def install(tier):
    if tier not in QUALITY_SAMPLES and tier != 'technical':
        raise ValueError(f'Unknown quality tier: {tier}')

    # Episode builders may reset Blender before creating their scene.
    @persistent
    def prepare(scene):
        try:
            settings = episode_quality(scene, tier)
            if not applied:
                render_preflight(scene)
                event('episode_quality', **settings)
                applied.append(settings)
            elif settings != applied[0]:
                raise ValueError('The scene changed render quality or engine during this shot')
        except (ValueError, RuntimeError) as error:
            # Blender logs handler exceptions and can still write a frame.
            event('episode_quality_error', error=str(error))
            raise

    applied = []
    bpy.app.handlers.render_init.append(prepare)


if __name__ == '__main__':
    install(sys.argv.pop(sys.argv.index('--') + 1))
