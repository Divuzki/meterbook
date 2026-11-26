import tempfile
import unittest
from pathlib import Path
import duckdb
from ingest import ingest,snapshot

class IncrementalImport(unittest.TestCase):
    def test_overlapping_exports(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            batches=root/'parts'
            db=duckdb.connect()
            csv=root/'invoice.csv'
            csv.write_text('line,cents\n1,200\n')
            self.assertEqual(ingest(db,csv,batches),ingest(db,csv,batches))
            csv.write_text('line,cents\n1,200\n2,-5\n')
            ingest(db,csv,batches)
            snapshot(db,'invoice','line',batches)
            self.assertEqual(db.sql('select sum(cents) from invoice').fetchone()[0],195)
            csv.write_text('line,cents\n1,300\n')
            ingest(db,csv,batches)
            with self.assertRaisesRegex(ValueError,'Conflicting'):
                snapshot(db,'changed','line',batches)

