import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, "skills/forkwing/scripts")
from core.javascript import imports


class JavaScriptImports(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def files(self, names):
        for name in names:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()

    def test_typescript(self):
        self.files(["shared/order.ts", "src/db/index.ts", "src/view.tsx", "src/fake.ts"])
        entry = self.root / "src/main.ts"
        entry.write_text("""import type {Order} from '../shared/order.js';
export {save} from './db';
const view=import('./view'); import('./'+page); // import './fake'
""")
        result = imports(dict(root=self.root, path="src/main.ts"))
        self.assertEqual(result["paths"], ["shared/order.ts", "src/db/index.ts", "src/view.tsx"])
        self.assertTrue(result["dynamic"])
        entry.write_text("""const page = 'view'; import('./'+page);
const text = "import './fake'"; /* require('./db') */""")
        self.assertEqual(imports(dict(root=self.root, path="src/main.ts"))["paths"], [])

    def test_contract(self):
        self.files(["web/config.js", "web/sdk.generated.js", "packages/types/index.ts"])
        (self.root / "web/link.js").symlink_to(self.root / "web/config.js")
        (self.root / "web/app.js").write_text("""const cfg=require('./config');
import {Order} from '@shop/types';
import './sdk.generated'; import './link';""")
        args = dict(root=self.root, path="web/app.js", contracts={"@shop/types":"packages/types/index.ts"})
        self.assertEqual(imports(args)["paths"], ["packages/types/index.ts", "web/config.js"])
        self.assertTrue(imports(dict(args, limit=1))["truncated"])
        with self.assertRaises(ValueError):
            imports(dict(args, path="web/link.js"))
