"""Build a reusable visible screw head for the reference-based hinge study."""
import argparse
from pathlib import Path

import build123d as cad

from scripts.common import filehash, writejson


def screw_head():
    """Model the observed rounded head and cross drive. Dimensions are illustrative."""
    head = cad.Cylinder(2.50, 1.30)
    top = head.faces().sort_by(cad.Axis.Z)[-1]
    head = cad.fillet(top.edges(), .27)
    bit_x = cad.Box(3.00, .64, 1.20).moved(cad.Location((0, 0, .75)))
    bit_y = cad.Box(.64, 3.00, 1.20).moved(cad.Location((0, 0, .75)))
    head = head - bit_x - bit_y
    head.label = 'cross_drive_head'
    head.color = cad.Color('silver')
    return head


def main(directory):
    directory.mkdir(parents=True, exist_ok=True)
    step = directory / 'cross-drive-head.step'
    cad.export_step(screw_head(), step)
    writejson(directory / 'fastener.asset.json', {
        'product': 'Cross-drive head for the 71B453U hinge exterior study',
        'manufacturer': 'Mechanical Video Next', 'model': '71B453U visual fastener proxy',
        'author': 'Mechanical Video Next',
        'origin': 'https://www.blum.com/images/560/420/4253917/corporate/media/bilder/produkte/scharniersysteme/anpassungen_2021/blum_clip-top_blumotion_cltsta110gerecki71b453u_4:3.jpg',
        'scope': 'Own reference-based head geometry for mounting visuals. Proportions are illustrative.',
        'rights': {'license': 'GPL-3.0-or-later', 'evidence': 'Repository LICENSE and fastener_cad.py',
                   'commercial_render': True, 'modify': True, 'redistribute_source': True,
                   'attribution': 'Mechanical Video Next'},
        'source': {'path': step.name, 'format': '.step', 'sha256': filehash(step)},
        'parts': {'mounting_head': 'cross_drive_head'}, 'max_dimension_m': [.0048, .0052],
    })


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    main(parser.parse_args().directory)
