"""Set the clip render tier at the episode's explicit Blender render call."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cinematic import QUALITY_SAMPLES, episode_quality
from render_preflight import event, render_preflight


def configure(scene):
    """Call after setting dimensions and before writing the first source frame."""
    quality = sys._mvn_episode_quality
    settings = episode_quality(scene, quality)
    render_preflight(scene)
    event('episode_quality', **settings)
    return settings


if __name__ == '__main__':
    delimiter = sys.argv.index('--')
    quality = sys.argv.pop(delimiter + 1)
    if quality not in QUALITY_SAMPLES:
        raise ValueError(f'Unknown quality tier: {quality}')
    sys._mvn_episode_quality = quality
