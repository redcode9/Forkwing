import unittest

from bench.upstreams import check_edition, OPENCODE_INTEGRITY


class Edition(unittest.TestCase):
    def test_same_revision_does_not_make_wrappers_interchangeable(self):
        meta = {"name": "oh-my-opencode", "main": "./dist/index.js", "version": "5.1.172"}
        lock = {"version": "5.1.172", "integrity": OPENCODE_INTEGRITY}
        check_edition(meta, lock)
        for override in ({"name": "oh-my-openagent"}, {"main": "./index.js"}):
            with self.assertRaises(ValueError):
                check_edition(dict(meta, **override), lock)
        for override in ({"integrity": "sha512-other"}, {"version": "latest"}):
            with self.assertRaises(ValueError):
                check_edition(meta, dict(lock, **override))
