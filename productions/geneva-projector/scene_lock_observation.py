"""Reframe the existing Geneva holding arc on the original drive clock."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'blender')]
import scene_transitions as source
from observation_path import observation_path

original_build = source.build


def build(shot):
    scene, pose, measure = original_build(shot)
    if shot != 3:
        return scene, pose, measure
    view = observation_path(scene.camera, (
        (0., (1.77,-.18,.98), (.05,-.28,3.), 9.65, 53, (.51,.56)),
        (1.12, (1.54,.12,1.06), (-.07,-.33,3.), 6.1, 52, (.48,.55)),
        (3.15, (1.54,.12,1.06), (-.07,-.33,3.), 6.1, 52, (.48,.55)),
        (5.35, (2.37,.01,1.07), (-.09,-.35,3.), 8.2, 48, (.50,.55)),
    ))

    def seek(seconds):
        pose(seconds)
        view(seconds)

    return scene, seek, measure


if __name__ == '__main__':
    runner = source.source['main']
    runner.__globals__['build'] = build
    runner()
