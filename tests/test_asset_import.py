"""Asset identity, install integrity and the normal episode dependency binding."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from mechanical_video_next import asset_import as assets
from scripts.common import filehash, writejson


class AssetImportTests(unittest.TestCase):
    def test_record_checks_rights_unit_and_mesh_names(self):
        with TemporaryDirectory() as temporary:
            record = Path(temporary) / 'asset.json'
            data = {'product': 'Fixture', 'manufacturer': 'Workshop', 'model': 'A', 'author': 'Team',
                    'origin': 'Drawing A', 'scope': 'Exterior', 'parts': {'body': 'Body'},
                    'max_dimension_m': [.01, .03],
                    'rights': {'license': 'CC-BY-4.0', 'evidence': 'License document',
                               'commercial_render': True, 'modify': True,
                               'redistribute_source': True, 'attribution': 'Team'},
                    'source': {'path': 'fixture.stl', 'sha256': '0' * 64,
                               'format': '.stl', 'unit': 'mm'}}
            writejson(record, data)
            self.assertEqual(assets.read_record(record), data)
            with self.assertRaisesRegex(ValueError, 'parts missing'):
                assets.verify_inventory(data, {'parts': [{'name': 'Merged'}]})
            with self.assertRaisesRegex(ValueError, 'outside expected range'):
                assets.verify_inventory(data, {'parts': [{'name': 'Body'}], 'dimensions_m': [10, 20, 30]})
            data['source'].pop('unit')
            writejson(record, data)
            with self.assertRaisesRegex(ValueError, 'declared source unit'):
                assets.read_record(record)
            data['rights']['commercial_render'] = False
            writejson(record, data)
            with self.assertRaisesRegex(ValueError, 'commercial render'):
                assets.read_record(record)

    def test_asset_bytes_and_inventory_are_shot_inputs(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            record = root / 'fixture.asset.json'
            writejson(record, {'record': 'data'})
            key = 'f' * 64
            with patch.object(assets, 'STORE', root):
                writejson(assets.pointer(record), {'key': key})
                dependencies = assets.asset_dependencies(root, {'asset_records': [record.name]})
            self.assertEqual(filehash(root / dependencies[0]), filehash(record))
            self.assertEqual(Path(dependencies[1]), root / 'converted' / key / 'assembly.blend')
            self.assertEqual(Path(dependencies[2]).name, 'assembly.inventory.json')
            with self.assertRaisesRegex(ValueError, 'distinct'):
                assets.shot_records({'asset_records': [record.name, record.name]})


if __name__ == '__main__':
    unittest.main()
