import tempfile
import unittest
from pathlib import Path
from meterbook import replay

class AllocationTest(unittest.TestCase):
    def test_late_credit_and_rule_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            first=replay('v1',out)
            original=(out/'v1.json').read_bytes()
            second=replay('v2',out)
            self.assertEqual(original,(out/'v1.json').read_bytes())
            self.assertEqual(sum(r['allocation'] for r in second),21801)
            self.assertEqual([r['allocation'] for r in second if r['workload']=='gpu'],[3000,7001])
            self.assertNotEqual(first,second)

