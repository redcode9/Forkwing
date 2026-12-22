import importlib.util
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location('repository', Path(__file__).resolve().parents[2] / 'skills/forkwing/scripts/core/repository.py')
repo = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(repo)


class IncrementalTest(unittest.TestCase):
    def test_hashes_dedup_and_changed_dependencies(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, 'a.py').write_text('import b\n')
            Path(root, 'b.py').write_text('old\n')
            args = {'root': root, 'paths': ['a.py', 'b.py', 'a.py']}
            first = repo.context_batch(args)['files']
            self.assertEqual([x['path'] for x in first], ['a.py', 'b.py'])
            args['hashes'] = {x['path']: x['hash'] for x in first}
            Path(root, 'b.py').write_text('new\n')
            second = repo.context_batch(args)['files']
            self.assertTrue(second[0]['unchanged'])
            self.assertEqual(second[1]['content'], 'new\n')
            self.assertFalse(second[1]['unchanged'])

    def test_rejects_oversize_and_unsafe_paths(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, 'large').write_bytes(b'x' * (repo.MAX_BYTES + 1))
            for path in ['../secret', 'large']:
                with self.assertRaises(ValueError):
                    repo.context_batch({'root': root, 'paths': [path]})

    def test_wire_limit(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, "a").write_text("日" * 100)
            args = dict(root=root, paths=["a"], max_bytes=300)
            with self.assertRaises(ValueError):
                repo.context_batch(args)
            args["max_bytes"] = 500
            self.assertEqual(len(repo.context_batch(args)["files"]), 1)


    def test_selective_cache(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, "small").write_text("x")
            Path(root, "big").write_text("x" * 500)
            args = dict(root=root, paths=["small", "big"])
            first = repo.context_batch(args)["files"]
            args["hashes"] = repo.reusable_hashes(first)
            self.assertEqual(list(args["hashes"]), ["big"])
            second = repo.context_batch(args)["files"]
            self.assertEqual(second[0]["content"], "x")
            self.assertTrue(second[1]["unchanged"])
            Path(root, "big").write_text("new")
            third = repo.context_batch(args)["files"]
            self.assertEqual(repo.reusable_hashes(third), {})


if __name__ == '__main__':
    unittest.main()


class PublicContextTests(unittest.TestCase):
    def test_changed_added_deleted_and_oversized(self):
        from bench.public_context import compare_files
        old = {'deleted.py': b'old', 'a.py': b'a'*200, 'b.py': b'old'}
        current = {'a.py': old['a.py'], 'b.py': b'new', 'new.py': b'new', 'large.py': b'x'*65537}
        result = compare_files(old, current)
        self.assertEqual(result['included'], 3)
        self.assertEqual(result['changed'], 2)
        self.assertEqual(result['deleted'], 1)
        self.assertEqual(result['oversized'], ['large.py'])
