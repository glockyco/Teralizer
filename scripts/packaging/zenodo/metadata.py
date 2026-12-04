"""Set the declared metadata and the description on the Zenodo draft.

The structured fields come from the candidate's zenodo.json, the description from
description.html next to this script. Everything else the draft holds stays.
The legacy deposit API rejects the draft's own grant identifiers on update, so this
uses the InvenioRDM draft API, which keeps funding, publisher and custom fields as
they are. Usage: ZENODO_TOKEN=... python metadata.py CANDIDATE_DIR RECORD_ID
"""

import datetime
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

candidate, record = Path(sys.argv[1]), sys.argv[2]
token = os.environ["ZENODO_TOKEN"]
url = f"https://zenodo.org/api/records/{record}/draft"
headers = {
    "Authorization": f"Bearer {token}",
    "Accept": "application/vnd.inveniordm.v1+json",
    "Content-Type": "application/json",
}


def call(method: str, body: dict | None = None) -> dict:
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(request) as response:
        return json.load(response)


declared = json.loads((candidate / "zenodo.json").read_text())["metadata"]
draft = call("GET")
metadata = draft["metadata"]


def affiliation(name: str) -> dict:
    """The entry of Zenodo's affiliation vocabulary with this name, which carries the ROR identifier.

    Zenodo appends the country to some names, such as "... Hagenberg (Austria)".
    """
    query = urllib.parse.urlencode({"q": f'"{name}"', "size": 25})
    with urllib.request.urlopen(
        f"https://zenodo.org/api/affiliations?{query}"
    ) as response:
        hits = json.load(response)["hits"]["hits"]
    ids = [
        hit["id"]
        for hit in hits
        if hit["name"] in (name, f"{name} ({hit.get('country_name')})")
    ]
    if len(ids) != 1:
        sys.exit(
            f"affiliation {name!r} matches {len(ids)} entries of Zenodo's vocabulary"
        )
    return {"id": ids[0]}


names = {name for creator in declared["creators"] for name in creator["affiliations"]}
affiliations = {name: affiliation(name) for name in sorted(names)}
creators = []
for creator in declared["creators"]:
    family, given = (part.strip() for part in creator["name"].split(",", 1))
    creators.append(
        {
            "person_or_org": {
                "type": "personal",
                "given_name": given,
                "family_name": family,
                "identifiers": [{"scheme": "orcid", "identifier": creator["orcid"]}],
            },
            "affiliations": [affiliations[name] for name in creator["affiliations"]],
        }
    )

metadata["title"] = declared["title"]
metadata["version"] = declared["version"]
# The draft keeps the day it was created. Run this again on the day of publication.
metadata["publication_date"] = datetime.date.today().isoformat()
metadata["description"] = (Path(__file__).parent / "description.html").read_text()
metadata["creators"] = creators
metadata["subjects"] = [{"subject": keyword} for keyword in declared["keywords"]]
metadata["related_identifiers"] = [
    {
        "identifier": item["identifier"],
        "scheme": item["scheme"],
        "relation_type": {"id": item["relation"].lower()},
    }
    for item in declared["related_identifiers"]
]
metadata["rights"] = [{"id": right["id"]} for right in metadata.get("rights", [])]
updated = call(
    "PUT",
    {
        key: draft[key]
        for key in ("access", "files", "pids", "custom_fields")
        if key in draft
    }
    | {"metadata": metadata},
)
# Until the files are uploaded, Zenodo reports them missing.
errors = [e for e in updated.get("errors") or [] if e["field"] != "files.enabled"]
for error in errors:
    print("error:", error, file=sys.stderr)
print(
    "metadata set:",
    updated["metadata"]["title"],
    "| version",
    updated["metadata"].get("version"),
    "|",
    len(updated["metadata"]["creators"]),
    "creators |",
    len(updated["metadata"].get("funding", [])),
    "funding entries | DOI",
    updated["pids"]["doi"]["identifier"],
)
sys.exit(1 if errors else 0)
