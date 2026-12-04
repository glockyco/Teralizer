#!/usr/bin/env bash
# After publication: download core and the two JARVIS corpora from the published
# record, compare the record's checksums with the candidate's, and run the smoke
# test on the downloads. A failed check keeps its work directory.
#
# Usage: check-published.sh RECORD_ID CANDIDATE_DIR WORK_DIR
# WORK_DIR must not exist, and Docker must be able to mount it, which rules out the
# temporary directory of macOS.
set -euo pipefail
record=$1
candidate=$(cd "$2" && pwd)
mkdir "$3"
work=$(cd "$3" && pwd)
cd "$work"

files=(checksums.sha256 release-manifest.json teralizer-replication-core.zip
    teralizer-replication-corpus-jarvis-scenarios.zip teralizer-replication-corpus-jarvis-benchmark.zip)
for file in "${files[@]}"; do
    curl -sfL -o "$file" "https://zenodo.org/records/$record/files/$file?download=1"
done
shasum -a 256 --check --ignore-missing checksums.sha256
cmp checksums.sha256 "$candidate/checksums.sha256"

for archive in teralizer-replication-*.zip; do unzip -q "$archive"; done
cd teralizer
export COMPOSE_PROJECT_NAME=published
./artifact smoke
./artifact clean
cd "$candidate" && rm -rf "$work"
echo "published record $record: downloads match the candidate and the smoke test passed"
