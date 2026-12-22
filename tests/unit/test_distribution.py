import unittest
from hashlib import sha256

from bench.distribution import verify


class Distribution(unittest.TestCase):
    def test_require_exact_public_artifacts_and_revision(self):
        expected = sha256(b"tested").hexdigest()
        valid = dict(version="1.2.0", latest="1.2.0", revision="a"*40, tag="a"*40,
                     build="a"*40, tested=expected, github=b"tested", registry=b"tested")
        verify(**valid)
        verify(**{**valid, "revision": "a"*64, "tag": "a"*64, "build": "a"*64})
        for key, wrong in dict(latest="1.1.0", tag="b"*40, build="b"*40,
                               github=b"changed", registry=b"changed").items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify(**{**valid, key: wrong})
