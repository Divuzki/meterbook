"""Content-addressed CSV batches saved as immutable Parquet partitions."""
import hashlib
import os
import tempfile
from pathlib import Path

def ingest(db, source, directory):
    directory.mkdir(parents=True, exist_ok=True)
    digest=hashlib.sha256()
    with source.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024),b''):
            digest.update(block)
    partition=directory/(digest.hexdigest()+'.parquet')
    if partition.exists():
        return partition
    with tempfile.NamedTemporaryFile(dir=directory,delete=False) as tmp:
        staging=Path(tmp.name)
    try:
        db.read_csv(str(source),header=True).write_parquet(str(staging))
        os.replace(staging,partition)
    finally:
        staging.unlink(missing_ok=True)
    return partition

def snapshot(db,name,key,directory):
    db.read_parquet(str(directory/'*.parquet')).distinct().create(name)
    if db.sql(f'select {key} from {name} group by 1 having count(*) > 1 limit 1').fetchone():
        raise ValueError(f'Conflicting source identifier in {name}')

