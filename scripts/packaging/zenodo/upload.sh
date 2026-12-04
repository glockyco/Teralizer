#!/usr/bin/env bash
# Upload a release candidate to its Zenodo draft, set the draft's metadata and compare
# the checksums Zenodo reports with the candidate's files. Never publishes.
#
# Usage: ZENODO_TOKEN=... upload.sh CANDIDATE_DIR DEPOSITION_ID
# The token needs only the deposit:write scope.
set -euo pipefail
candidate=$1
deposition=$2
: "${ZENODO_TOKEN:?set ZENODO_TOKEN to a token with the deposit:write scope}"
api=https://zenodo.org/api/deposit/depositions/$deposition
auth="Authorization: Bearer $ZENODO_TOKEN"

current=$(curl -sf -H "$auth" "$api")
[[ $(jq -r .submitted <<<"$current") == false ]] || { echo "deposition is published" >&2; exit 1; }

python3 "$(dirname "$0")/metadata.py" "$candidate" "$deposition"
bucket=$(jq -r .links.bucket <<<"$current")
existing=$(curl -sf -H "$auth" "$api/files" | jq -r '.[].filename')
cd "$candidate"
for file in $(cut -c67- checksums.sha256) checksums.sha256; do
    if grep -qx "$file" <<<"$existing"; then
        echo "already uploaded: $file"
        continue
    fi
    echo "uploading $file"
    curl -sf --retry 3 -H "$auth" --upload-file "$file" "$bucket/$file" >/dev/null
done

# Zenodo reports MD5 checksums. Compare each with the local file.
reported=$(curl -sf -H "$auth" "$api/files" | jq -r '.[] | "\(.checksum)  \(.filename)"' | sort -k2)
expected=$(for file in $(cut -c67- checksums.sha256) checksums.sha256; do
    echo "$(openssl md5 -r "$file" | cut -d' ' -f1)  $file"
done | sort -k2)
if diff <(echo "$expected") <(echo "$reported"); then
    echo "all $(wc -l <<<"$expected" | tr -d ' ') files match"
else
    echo "remote files differ from the candidate" >&2
    exit 1
fi
