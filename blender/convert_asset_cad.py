"""Use the existing CAD environment to tessellate exchange geometry for Blender."""
import argparse
from pathlib import Path

import build123d as cad
from OCP.IGESControl import IGESControl_Reader
from OCP.IFSelect import IFSelect_RetDone


def convert(source, target, linear, angular):
    if source.suffix.lower() in {'.step', '.stp'}:
        shape = cad.import_step(source)
    else:
        reader = IGESControl_Reader()
        if reader.ReadFile(str(source)) != IFSelect_RetDone or not reader.TransferRoots():
            raise ValueError(f'Unable to transfer IGES geometry from {source}')
        # The neutral IGES reader cannot establish component identity or hierarchy.
        shape = cad.Shape.cast(reader.OneShape())
        shape.label = source.stem
    if not cad.export_gltf(shape, target, binary=True, linear_deflection=linear,
                           angular_deflection=angular):
        raise ValueError(f'Unable to tessellate {source}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('target', type=Path)
    parser.add_argument('linear', type=float)
    parser.add_argument('angular', type=float)
    args = parser.parse_args()
    convert(args.source, args.target, args.linear, args.angular)
