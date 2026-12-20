"""Validate text objects before the headless episode renderer produces frames."""

import sys
from pathlib import Path

import bpy
from bpy.app.handlers import persistent

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mechanical_video_next.viewer_text import check


@persistent
def check_scene(scene):
    for obj in scene.objects:
        if obj.type == 'FONT' and not obj.hide_render:
            try:
                check(obj.data.body)
            except ValueError as error:
                print(f'MVN_VIEWER_TEXT_ERROR: {obj.name}: {error}', file=sys.stderr, flush=True)
                # Blender logs handler exceptions and can still produce a frame.
                # Exit the isolated renderer before it writes invalid footage.
                import os
                os._exit(7)


bpy.app.handlers.render_init.append(check_scene)
