#!/usr/bin/env bash
# The whole build on one machine, stage by stage. A finished stage leaves a marker in /mnt/work/done and is skipped
# on the next start, so the script can be run again after a failure.
#   bash cloud/run_pipeline.sh [stage ...]        without arguments: all stages in order
# GCS_BUCKET is optional: if it is set, the logs and the package are copied there.
# Needs what cloud/vm_setup.sh prepares: /mnt/work/venv (rdfizer 4.7.5.14, rdflib, pyoxigraph), Apache Jena 5.2.0,
# the graph file of 28 October and this folder as /mnt/work/build. mahsa/03-json-knowledge-graph is step 3 of
# GuideLineKG with ds-ontology-tables.ttl and mapping-json.rml.ttl in the version of 23 November 2026.
set -uo pipefail
W=/mnt/work
B=$W/build
S5=$B/05-page-mentions
S3=$B/mahsa/03-json-knowledge-graph
NQ=$W/guidelineKG_final_28_10.nq.gz
PY=$W/venv/bin/python
BUCKET=${GCS_BUCKET:-}
N=$(nproc)
export PYTHONUTF8=1
mkdir -p $W/done $W/logs

note() { echo "$(date -u +%FT%TZ) $*" | tee -a $W/logs/progress.log; [ -n "$BUCKET" ] && gcloud storage cp -q $W/logs/progress.log $BUCKET/logs/progress.log || true; }

stage() {                                   # stage <name> <command ...>
  local name=$1; shift
  if [ -f $W/done/$name ]; then return 0; fi
  note "start $name"
  local t0=$SECONDS
  if "$@" > $W/logs/$name.log 2>&1; then
    touch $W/done/$name
    note "done  $name ($((SECONDS - t0)) s): $(tail -n 1 $W/logs/$name.log | cut -c1-300)"
  else
    note "FAILED $name ($((SECONDS - t0)) s): $(tail -n 3 $W/logs/$name.log | tr '\n' ' ' | cut -c1-600)"
    [ -n "$BUCKET" ] && gcloud storage cp -q $W/logs/$name.log $BUCKET/logs/$name.log || true
    exit 1
  fi
  [ -n "$BUCKET" ] && gcloud storage cp -q $W/logs/$name.log $BUCKET/logs/$name.log || true
}

jena() {
  $W/apache-jena-5.2.0/bin/riot --validate $S5/output/knowledge_graph_page_mentions.nt > $W/logs/jena_riot.txt 2>&1
  local code=$?
  local errors=$(grep -c 'ERROR' $W/logs/jena_riot.txt) warnings=$(grep -c 'WARN' $W/logs/jena_riot.txt)
  echo "$errors errors, $warnings warnings (exit code $code)" | tee $S5/output/JENA.txt
  [ $code -eq 0 ] && [ "$errors" = 0 ] && [ "$warnings" = 0 ]
}

step3_strict() {                            # how much of the step 3 output a strict N-Triples parser accepts
  $W/apache-jena-5.2.0/bin/riot --validate $S3/output_json/knowledge_graph_json.nt > $W/logs/jena_step3.txt 2>&1
  echo "exit code $?; $(grep -c 'ERROR' $W/logs/jena_step3.txt) errors, $(grep -c 'WARN' $W/logs/jena_step3.txt) warnings" | tee $B/step3-run/JENA_STEP3.txt
  grep -m 5 'ERROR' $W/logs/jena_step3.txt >> $B/step3-run/JENA_STEP3.txt || true
}

types() {                                   # prefer pure MRSTY_2026AA.RRF when present (100% coverage); else combine available releases
  if [ -f "$W/umls/MRSTY_2026AA.RRF" ]; then
    $PY $S5/src/stage_semantic_types.py --runs $S5/work/runs --tree $W/umls_semantic_type_tree.tsv --mrsty 2026AA=$W/umls/MRSTY_2026AA.RRF
  else
    local extra=""
    for f in $W/umls/MRSTY_*.RRF; do [ -f "$f" ] && extra="$extra --mrsty $(basename $f .RRF | cut -d_ -f2)=$f"; done
    $PY $S5/src/stage_semantic_types.py --runs $S5/work/runs --tree $W/umls_semantic_type_tree.tsv --kb 2022AB=$W/umls_2022_ab_cat0129.jsonl $extra
  fi
}

all="extract csv types rdfizer verify jena level4 step3 step3_repair step3_strict links queries package"
for name in ${@:-$all}; do
  case $name in
    extract)  stage extract  $PY $S5/src/stage_from_graph.py extract --nq $NQ --db $S5/work/stage.sqlite --workers $((N - 2)) ;;
    csv)      stage csv      $PY $S5/src/stage_from_graph.py csv --db $S5/work/stage.sqlite --out $S5/work/runs --workers $((N - 1)) ;;
    types)    stage types    types ;;
    rdfizer)  stage rdfizer  $PY $S5/src/run_batch.py --runs $S5/work/runs --out $S5/output --workers $((N - 2)) ;;
    verify)   stage verify   $PY $S5/src/verify_output.py --runs $S5/work/runs --out $S5/output --base-ontology $S3/ontology/ds-ontology-tables.ttl --db $S5/work/stage.sqlite --workers 5 ;;
    jena)     stage jena     jena ;;
    level4)   stage level4   $PY $B/level4-json/export_level4_json.py --nq $NQ --out $B/level4-json/level4-dataset-full ;;
    step3)    stage step3    $PY $B/step3-run/run_step3_parallel.py --step3 $S3 --input $B/level4-json/level4-dataset-full --report $B/step3-run/step3_report.json --workers $N --resume --no-merge --allow-failures ;;
    step3_repair) stage step3_repair $PY $B/step3-run/run_step3_parallel.py --step3 $S3 --input $B/level4-json/level4-dataset-full --report $B/step3-run/step3_repair_report.json --workers $N --resume --join-broken-lines ;;
    step3_strict) stage step3_strict step3_strict ;;
    links)    stage links    $PY $S5/src/verify_links_to_step3.py --runs $S5/work/runs --level4 $B/level4-json/level4-dataset-full --step3 $S3/output_json/per_unit --merged $S3/output_json/knowledge_graph_json.nt --out $S5/output/LINKS_TO_STEP3.json ;;
    queries)  stage queries  $PY $S5/src/run_queries.py --step3 $S3/output_json/knowledge_graph_json.nt --step5 $S5/output --queries $S5/queries --out $S5/queries/results ;;
    package)  stage package  bash -c "$PY $S5/src/fill_readme.py --step3-output $S3/output_json/knowledge_graph_json.nt && $PY $B/package.py --step3 $S3 --out $W/GuideLineKG_step5.zip && sha256sum $W/GuideLineKG_step5.zip > $W/GuideLineKG_step5.zip.sha256 && { [ -z \"$BUCKET\" ] || gcloud storage cp -q $W/GuideLineKG_step5.zip $W/GuideLineKG_step5.zip.sha256 $BUCKET/out/; } && tail -n 1 $W/GuideLineKG_step5.zip.sha256" ;;
    *) echo "unknown stage $name"; exit 2 ;;
  esac
done
note "pipeline finished: ${@:-$all}"
