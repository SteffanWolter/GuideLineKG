"""Run step 3 (03-json-knowledge-graph/src/run_json_batch.py) over a folder of Level-4 JSON files with several processes.

  python run_step3_parallel.py --step3 <03-json-knowledge-graph> --input <folder of *.json> --report <report.json>
                               [--workers 8] [--resume] [--no-merge] [--allow-failures] [--join-broken-lines]

run_json_batch.py maps one file after the other, which takes hours for 3,264 files. This script imports that module
and calls its own functions without changing them: process_one() for every file (RDFizer, rescope, enrich), here in
a process pool, and then merge_all() (normalize surface forms, connect navigation, write the merged graph). The
outputs are the ones run_json_batch.py writes: <step3>/output_json/per_unit/<file>.nt and
<step3>/output_json/knowledge_graph_json.nt.

A file that fails is recorded in the report with its error and the run goes on. (run_json_batch.py itself catches
CalledProcessError, RuntimeError and ValueError; the parser error of rdflib described below is none of these and
ends its batch.)

--resume              skips the files that already have a per-unit output.
--no-merge            stops before merge_all(), which loads every per-unit file into one rdflib graph.
--allow-failures      exit code 0 even if files failed.
--join-broken-lines   SDM-RDFizer writes a line break inside a JSON value as it is (of CR LF in the text the carriage
                      return reaches the literal), so for rdflib the statement ends in the middle and it rejects
                      the file ("Invalid line"). With this option the output of RDFizer is repaired before
                      process_one() reads it: a raw line break inside a literal is written as the escape \\r or
                      \\n. Nothing else is changed, and no file of step 3 is edited: the module's run_rdfizer() is
                      wrapped at run time. The report lists the files and the number of line breaks.
"""
import argparse
import configparser
import json
import re
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

STATEMENT = re.compile(rb'^<[^>]*> <[^>]*> (?:<[^>]*>|"(?:[^"\\]|\\.)*"(?:\^\^<[^>]*>|@[A-Za-z-]+)?)\s*\.\s*$')
_joined = 0


def join_broken_lines(path):
    """Write every raw line break inside a literal as an escape. A line feed has split the statement over several
    physical lines: they are joined with \\n. A carriage return stands inside the line (rdflib ends a line there
    too): it becomes \\r. Returns the number of line breaks written as escapes."""
    out, pending, repaired = [], None, 0
    for line in path.read_bytes().split(b'\n'):
        if pending is None:
            if not line.strip() or STATEMENT.match(line):
                pending, complete = line, True
            else:
                pending, complete = line, False
        else:
            pending = (pending[:-1] + b'\\r' if pending.endswith(b'\r') else pending) + b'\\n' + line
            repaired += 1
            complete = bool(STATEMENT.match(pending))
        if complete:
            body = pending.rstrip(b'\r')
            repaired += body.count(b'\r')
            out.append(body.replace(b'\r', b'\\r') + pending[len(body):])
            pending = None
    if pending is not None:
        out.append(pending)                                     # not a statement even when joined: left for the parser to report
    if repaired:
        path.write_bytes(b'\n'.join(out))
    return repaired


def module(step3, repair):
    sys.path.insert(0, str(Path(step3) / 'src'))
    import run_json_batch
    if repair and not getattr(run_json_batch, '_wrapped', False):
        original = run_json_batch.run_rdfizer

        def run_rdfizer(config_path):
            global _joined
            original(config_path)
            config = configparser.ConfigParser()
            config.read(config_path)
            output = Path(config['datasets']['output_folder']) / (config['datasets']['name'] + '.nt')
            _joined = join_broken_lines(output) if output.exists() else 0

        run_json_batch.run_rdfizer, run_json_batch._wrapped = run_rdfizer, True
    return run_json_batch


def one(job):
    global _joined
    step3, source, repair = job
    m = module(step3, repair)
    source, _joined = Path(source), 0
    target = m.PER_UNIT_DIR / f'{source.stem}.nt'
    try:
        raw, final = m.process_one(source, target)
        return source.name, raw, final, None, _joined
    except Exception as e:                                       # every failure is recorded and the run goes on
        detail = e.stderr[-1500:] if isinstance(e, subprocess.CalledProcessError) and e.stderr else str(e)
        return source.name, 0, 0, f'{type(e).__name__}: {detail[:600]}', _joined


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--step3', type=Path, required=True)
    ap.add_argument('--input', type=Path, required=True)
    ap.add_argument('--report', type=Path, required=True)
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--resume', action='store_true')
    ap.add_argument('--no-merge', action='store_true')
    ap.add_argument('--allow-failures', action='store_true')
    ap.add_argument('--join-broken-lines', action='store_true')
    a = ap.parse_args()
    step3 = a.step3.resolve()
    m = module(step3, False)
    files = sorted(a.input.resolve().glob('*.json'))
    todo = [f for f in files if not (a.resume and (m.PER_UNIT_DIR / f'{f.stem}.nt').exists())]
    t0, done, failed, repaired, raw_total, final_total = time.time(), 0, {}, {}, 0, 0
    with ProcessPoolExecutor(a.workers) as pool:
        for name, raw, final, error, joins in pool.map(one, [(str(step3), str(f), a.join_broken_lines) for f in todo], chunksize=2):
            done += 1
            if error:
                failed[name] = error
            if joins:
                repaired[name] = joins
            raw_total, final_total = raw_total + raw, final_total + final
            if done % 100 == 0 or done == len(todo):
                print(f'{done} of {len(todo)} files, {len(failed)} failed, {time.time() - t0:.0f} s', flush=True)
    per_unit = [m.PER_UNIT_DIR / f'{f.stem}.nt' for f in files if (m.PER_UNIT_DIR / f'{f.stem}.nt').exists()]
    lines = 0
    for path in per_unit:
        with open(path, 'rb') as f:
            lines += sum(1 for _ in f)
    rep = {'input_files': len(files), 'attempted_in_this_run': len(todo), 'mapped_in_this_run': len(todo) - len(failed), 'per_unit_files': len(per_unit),
           'join_broken_lines': a.join_broken_lines, 'files_with_joined_line_breaks': repaired, 'failed': failed,
           'statements_after_rdfizer_in_this_run': raw_total, 'statements_after_rescope_and_enrich_in_this_run': final_total,
           'statements_in_per_unit_files': lines, 'seconds_mapping': round(time.time() - t0)}
    a.report.write_text(json.dumps(rep, indent=1), encoding='utf-8')
    if not a.no_merge:
        t1 = time.time()
        rep['merged_statements'] = m.merge_all(per_unit, m.COMBINED_OUTPUT)
        rep['seconds_merge'] = round(time.time() - t1)
        a.report.write_text(json.dumps(rep, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in rep.items() if k not in ('failed', 'files_with_joined_line_breaks')}), f'failed: {len(failed)}, repaired: {len(repaired)}')
    if failed and not a.allow_failures:
        sys.exit(1)


if __name__ == '__main__':
    main()
