#!/usr/bin/env bash
# Startup script of the build machine (Debian 12, n2-highmem-8, one local NVMe SSD as work disk). It only prepares the machine:
# work disk on /mnt/work, Python environment with SDM-RDFizer 4.7.5.14, Apache Jena and the graph file from the
# bucket. The build itself is started by hand:
#   gcloud storage cp "$GCS_BUCKET/bundle.tgz" /mnt/work/ && mkdir -p /mnt/work/build
#   tar xzf /mnt/work/bundle.tgz -C /mnt/work/build && nohup bash /mnt/work/build/cloud/run_pipeline.sh > /mnt/work/pipeline.out 2>&1 &
# bundle.tgz is this folder without work/, output/ and the JSON files (they are written by the build).
set -euo pipefail
BUCKET=${GCS_BUCKET:?Set GCS_BUCKET to your storage bucket prefix, e.g. gs://my-bucket/step5}
GRAPH=${SOURCE_GRAPH_URI:?Set SOURCE_GRAPH_URI to your guidelineKG_final_28_10.nq.gz URI}
W=/mnt/work
if [ -f $W/SETUP_DONE ]; then exit 0; fi
if ! mountpoint -q $W; then
  mkfs.ext4 -q -F /dev/disk/by-id/google-local-nvme-ssd-0
  mkdir -p $W
  mount -o discard,defaults /dev/disk/by-id/google-local-nvme-ssd-0 $W
fi
chmod 777 $W
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq python3-venv python3-pip default-jre-headless unixodbc unzip zip pigz > /dev/null     # unixodbc: rdfizer imports pyodbc
python3 -m venv $W/venv
$W/venv/bin/pip install -q --upgrade pip
$W/venv/bin/pip install -q rdfizer==4.7.5.14 'rdflib>=7.0' pyoxigraph
cd $W
curl -sSfL -o jena.tgz https://archive.apache.org/dist/jena/binaries/apache-jena-5.2.0.tar.gz
tar xzf jena.tgz && rm jena.tgz
gcloud storage cp -q $GRAPH $W/guidelineKG_final_28_10.nq.gz
echo "2152f227c33e69ba5739b1d7b15f907551b0f7495290d203899286656059f982  $W/guidelineKG_final_28_10.nq.gz" | sha256sum -c -
# the knowledge base of the scispaCy linker (UMLS 2022AB) and its list of semantic types: source of the semantic types
SCISPACY=https://ai2-s2-scispacy.s3-us-west-2.amazonaws.com/data
curl -sSfL -o $W/umls_2022_ab_cat0129.jsonl $SCISPACY/kbs/2023-04-23/umls_2022_ab_cat0129.jsonl
curl -sSfL -o $W/umls_semantic_type_tree.tsv $SCISPACY/umls_semantic_type_tree.tsv
echo "1e5d2e0257ca7874daf559f5bf433ec5955bb98b9ae32f716007bd6288d2eeeb  $W/umls_2022_ab_cat0129.jsonl" | sha256sum -c -
echo "c16537c4b324bfcfa49fbf71b4c42e056db8580a9f2068513b40a35050ef7c93  $W/umls_semantic_type_tree.tsv" | sha256sum -c -
# licensed UMLS semantic type files (MRSTY_<release>.RRF), from the private bucket folder; used by the stage types
mkdir -p $W/umls
gcloud storage cp -q "$BUCKET/umls/*" $W/umls/ || true
$W/venv/bin/pip freeze > $W/pip_freeze.txt
date -u +%FT%TZ > $W/SETUP_DONE
gcloud storage cp -q $W/SETUP_DONE $BUCKET/logs/SETUP_DONE
