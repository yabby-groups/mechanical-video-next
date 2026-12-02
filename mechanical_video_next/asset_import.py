"""Prepare source-bound visual assets for the existing episode renderer."""
from importlib.metadata import version
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from urllib.parse import urlsplit
from urllib.request import urlopen

from scripts.common import ROOT, digest, filehash, read_input_json, writejson

IMPORT = ROOT / 'blender/import_asset.py'
CONVERT = ROOT / 'blender/convert_asset_cad.py'
STORE = ROOT / 'assets/assemblies'
CAD = {'.step', '.stp', '.igs', '.iges'}
FORMATS = CAD | {'.stl', '.obj', '.fbx', '.glb', '.gltf', '.blend'}
UNITS = {'m': 1., 'cm': .01, 'mm': .001, 'in': .0254}


def read_record(path):
    record = read_input_json(path)
    rights = record['rights']
    for field in ('product', 'manufacturer', 'model', 'author', 'origin', 'scope'):
        if not isinstance(record.get(field), str) or not record[field].strip():
            raise ValueError(f'Asset record needs {field}: {path}')
    if (not rights.get('license') or rights['license'].lower() in {'unknown', 'none', 'noassertion', 'unlicensed'}
            or not rights.get('evidence') or rights.get('commercial_render') is not True
            or rights.get('modify') is not True or type(rights.get('redistribute_source')) is not bool
            or 'attribution' not in rights):
        raise ValueError(f'Asset needs evidenced commercial render and modification rights: {path}')
    source = record['source']
    if (source['format'] not in FORMATS or len(source['sha256']) != 64
            or any(c not in '0123456789abcdef' for c in source['sha256'])
            or ('url' in source) == ('path' in source)):
        raise ValueError(f'Asset source needs a pinned SHA-256, supported format and one locator: {path}')
    if source['format'] in {'.stl', '.obj'} and source.get('unit') not in UNITS:
        raise ValueError(f'Unitless mesh needs a declared source unit: {path}')
    parts = record['parts']
    if (not isinstance(parts, dict) or not parts
            or any(not isinstance(name, str) or not name.strip() for name in parts.values())
            or len(set(parts.values())) != len(parts)
            or (record.get('assembly', False) and len(parts) < 2)):
        raise ValueError(f'Asset needs a unique object name for each intended part: {path}')
    size = record['max_dimension_m']
    if len(size) != 2 or not all(math.isfinite(v) for v in size) or not 0 < size[0] <= size[1]:
        raise ValueError(f'Invalid expected size bounds: {path}')
    for name, default in [('linear_mm', .08), ('angular_rad', .20)]:
        value = record.get('tessellation', {}).get(name, default)
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f'Invalid CAD tessellation setting {name}: {path}')
    return record


def shot_records(cut):
    records = cut.get('asset_records', [])
    if (not isinstance(records, list) or any(not isinstance(name, str) or not name.strip()
                                             for name in records) or len(set(records)) != len(records)):
        raise ValueError('Asset records must be distinct source record paths')
    return records


def pointer(record_path):
    return STORE / 'records' / (filehash(record_path) + '.json')


def installed(record_path):
    locator = read_input_json(pointer(record_path))
    key = locator['key']
    if len(key) != 64 or any(c not in '0123456789abcdef' for c in key):
        raise ValueError(f'Invalid local asset cache key: {record_path}')
    return STORE / 'converted' / key


def acquire(record_path, source):
    if 'path' in source:
        original = (record_path.parent / source['path']).resolve(strict=True)
        if filehash(original) != source['sha256'] or original.suffix.lower() != source['format']:
            raise ValueError(f'Local asset source differs from its pinned format or hash: {original}')
        return original
    url = source['url']
    if urlsplit(url).scheme != 'https':
        raise ValueError('Asset download requires an HTTPS source')
    original = STORE / 'originals' / source['sha256'] / ('source' + source['format'])
    original.parent.mkdir(parents=True, exist_ok=True)
    if not original.is_file():
        with TemporaryDirectory(dir=original.parent) as temp:
            candidate = Path(temp) / original.name
            with urlopen(url, timeout=45) as response, candidate.open('wb') as stream:
                if urlsplit(response.url).scheme != 'https':
                    raise ValueError('Asset download redirected outside HTTPS')
                shutil.copyfileobj(response, stream)
            if filehash(candidate) != source['sha256']:
                raise ValueError(f'Download hash mismatch: {url}')
            candidate.replace(original)
    if filehash(original) != source['sha256']:
        raise ValueError(f'Cached original differs from its pinned hash: {original}')
    return original


def verify_inventory(record, inventory):
    missing = set(record['parts'].values()) - {part['name'] for part in inventory['parts']}
    if missing:
        raise ValueError(f'Intended asset parts missing: {sorted(missing)}')
    low, high = record['max_dimension_m']
    dimensions = inventory['dimensions_m']
    if not all(math.isfinite(value) for value in dimensions) or not low <= max(dimensions) <= high:
        raise ValueError(f'Asset dimensions {dimensions} are outside expected range {low}–{high} m')


def prepare(record_path):
    from .blender_runtime import blender_executable, run_blender
    from .workflow import lock

    record = read_record(record_path)
    source = record['source']
    suffix = source['format']
    blender = blender_executable()
    recipe = {'source_sha256': source['sha256'], 'format': suffix, 'unit': source.get('unit'),
              'blender': [str(blender), blender.stat().st_mtime_ns], 'import': filehash(IMPORT),
              'assembly': record.get('assembly', False),
              'source_name': Path(source.get('path', 'source' + suffix)).name}
    if suffix in CAD:
        recipe['cad'] = [filehash(CONVERT), version('build123d'), version('cadquery-ocp-novtk')]
        recipe['tessellation'] = record.get('tessellation', {})
    key = digest(recipe)
    target = STORE / 'converted' / key
    locator = pointer(record_path)
    started = time.monotonic()
    with lock(ROOT / 'work/asset-import.lock', wait=True):
        original = acquire(record_path, source)
        hit = target.is_dir()
        if not hit:
            target.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=target.parent) as temp:
                folder = Path(temp)
                render_input = original
                if suffix in CAD:
                    render_input = folder / 'converted.glb'
                    settings = recipe['tessellation']
                    subprocess.run([sys.executable, str(CONVERT), str(original), str(render_input),
                                    str(settings.get('linear_mm', .08)), str(settings.get('angular_rad', .20))],
                                   check=True, stdout=sys.stderr)
                command = ['--factory-startup', '--disable-autoexec', '--python-exit-code', '1',
                           '--python', IMPORT, '--', render_input, folder / 'assembly.blend',
                           '--unit-scale', str(UNITS.get(source.get('unit'), 1.))]
                if not record.get('assembly'):
                    command.append('--allow-part')
                with lock(ROOT / 'work/production.lock', wait=True):
                    run_blender(command, log=folder / 'import.log', name='visual-asset-import')
                names = ('assembly.blend', 'assembly.inventory.json')
                verify_inventory(record, read_input_json(folder / names[1]))
                writejson(folder / 'complete.json', {name: filehash(folder / name) for name in names})
                folder.rename(target)
        expected = read_input_json(target / 'complete.json')
        if set(expected) != {'assembly.blend', 'assembly.inventory.json'} or any(
                filehash(target / name) != sha for name, sha in expected.items()):
            raise ValueError(f'Converted asset cache integrity mismatch: {target}')
        inventory = read_input_json(target / 'assembly.inventory.json')
        verify_inventory(record, inventory)
        locator.parent.mkdir(parents=True, exist_ok=True)
        writejson(locator, {'key': key, 'original_sha256': source['sha256']})
    return {'path': str(target), 'cache_hit': hit, 'seconds': round(time.monotonic() - started, 3),
            'triangles': inventory['triangles'], 'dimensions_m': inventory['dimensions_m']}


def asset_dependencies(episode, cut):
    """Include legal, identity and rendered-geometry inputs in the shot cache key."""
    inputs = list(cut.get('scene_inputs', ()))
    for name in shot_records(cut):
        record_path = episode / name
        folder = installed(record_path)
        inputs.extend((name, str(folder / 'assembly.blend'), str(folder / 'assembly.inventory.json')))
    return inputs
