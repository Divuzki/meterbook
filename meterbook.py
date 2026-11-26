"""Replay one synthetic October invoice, including its November adjustment."""
import argparse
import json
import platform
import subprocess
import time
from pathlib import Path

import duckdb
import tempfile
from ingest import ingest,snapshot

ROOT = Path(__file__).resolve().parent


def replay(version, out):
    out.mkdir(parents=True, exist_ok=True)
    db = duckdb.connect()
    for name, key in [('invoice', 'line'), ('usage', 'event')]:
        batches=out/'partitions'/name
        sources=['invoice','credit'] if name=='invoice' else ['usage']
        for source in sources:
            ingest(db,ROOT/'fixtures'/f'{source}.csv',batches)
        snapshot(db,name,key,batches)
    db.sql((ROOT / 'rules' / f'{version}.sql').read_text()).create('weights')
    # Largest remainder allocation, with team name as a deterministic tie breaker.
    report = db.sql("""
        with shares as (
          select line, workload, cents, team, weight, sum(weight) over(partition by line) as total
          from invoice cross join weights where workload='gpu'
        ), parts as (
          select *, abs(cents)*weight//total as base,
            row_number() over(partition by line order by abs(cents)*weight%total desc, team) as priority
          from shares
        )
        select line, workload, team, cast(sign(cents)*(base + case when priority <=
          abs(cents)-sum(base) over(partition by line) then 1 else 0 end) as bigint) as allocation
        from parts union all select line, workload, case when workload='search' then 'Search'
        else 'Unallocated' end, cents from invoice where workload <> 'gpu' order by line,team
    """)
    rows = [dict(zip(report.columns, row), rule=version) for row in report.fetchall()]
    for line, cents in db.sql('select line,cents from invoice').fetchall():
        assert sum(r['allocation'] for r in rows if r['line']==line) == cents
    dest = out / f'{version}.json'
    encoded = json.dumps(rows, indent=2)
    if dest.exists() and dest.read_text() != encoded:
        raise ValueError('Report already exists with different inputs. Choose a new directory.')
    dest.write_text(encoded)
    return rows


def benchmark():
    db = duckdb.connect()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        source=root/'million.csv'
        db.sql("select i as line, i%137 as cents from range(1000000) t(i)").write_csv(str(source),header=True)
        start=time.perf_counter()
        ingest(db,source,root/'parts')
        snapshot(db,'invoice','line',root/'parts')
        count,cents=db.sql('select count(*),sum(cents) from invoice').fetchone()
        elapsed=time.perf_counter()-start
    db.close()
    print(json.dumps(dict(rows=count,cents=cents,seconds=elapsed,
        processor=platform.processor(), platform=platform.platform(), duckdb=duckdb.__version__,
        commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()), indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--benchmark',action='store_true')
    p.add_argument('--out',type=Path,default=Path('public'))
    args=p.parse_args()
    if args.benchmark:
        benchmark()
    else:
        for rule in ('v1','v2'):
            replay(rule,args.out)

