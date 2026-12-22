import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, 'skills/forkwing/scripts')
from core.repository import python_imports


class ImportTests(unittest.TestCase):
    def test_static_paths_only(self):
        with tempfile.TemporaryDirectory() as root:
            pkg = Path(root, 'pkg')
            pkg.mkdir()
            for name in ('__init__', 'model', 'util'):
                (pkg / (name + '.py')).write_text('raise RuntimeError()')
            (pkg / 'link.py').symlink_to(pkg / 'model.py')
            entry = pkg / 'app.py'
            entry.write_text('from . import model, link\nimport pkg.util as u\nimport sys\n'
                             'from pkg.model import x\nraise RuntimeError()')
            args = dict(root=root, path='pkg/app.py')
            self.assertEqual(python_imports(args), dict(
                paths=['pkg/__init__.py', 'pkg/model.py', 'pkg/util.py'], truncated=False))
            entry.write_text('from broken import')
            for name in ('pkg/app.py', 'pkg/link.py', '../app.py', 'app.txt'):
                with self.assertRaises(ValueError):
                    python_imports(dict(args, path=name))

    def test_import_root_keeps_repository_paths(self):
        with tempfile.TemporaryDirectory() as root:
            src = Path(root, 'backend/src')
            pkg = src / 'pkg'
            pkg.mkdir(parents=True)
            (pkg / '__init__.py').touch()
            (pkg / 'model.py').touch()
            (src / 'helper.py').touch()
            (Path(root) / 'helper.py').touch()
            (pkg / 'app.py').write_text(
                'import helper\nfrom pkg import model\nfrom .. import helper2\n')
            (src / 'helper2.py').touch()
            args = dict(root=root, path='backend/src/pkg/app.py', import_root='backend/src')
            result = python_imports(args)
            self.assertEqual(result, dict(paths=[
                'backend/src/helper.py', 'backend/src/pkg/__init__.py',
                'backend/src/pkg/model.py'], truncated=False))
            for invalid in ('', None, '../backend', 'back', 'backend/src/pkg/app.py',
                            'backend/src/', '/backend/src', 'backend/./src'):
                with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                    python_imports(dict(args, import_root=invalid))
