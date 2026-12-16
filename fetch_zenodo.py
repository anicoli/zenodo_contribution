import json
import urllib.parse
import requests

# --- CONFIGURATION ---
# Provide your ORCID (recommended) OR set ORCID = None and use AUTHOR_NAME
ORCID = "0000-0001-6177-9749"  # e.g., "0000-0002-1825-0097"
AUTHOR_NAME = "Nicoli, Alessandro"    # e.g., "Nicoli, Mario" (or "First Last")

# Optional: Personal access token (needed only for restricted/private records)
ACCESS_TOKEN = None
# ---------------------


def fetch_zenodo_records(orcid=None, name=None, token=None):
    base_url = "https://zenodo.org/api/records"

    if orcid and orcid.strip() and orcid.strip() != "0000-0000-0000-0000":
        query = f'metadata.creators.person_or_org.identifiers.identifier:"{orcid.strip()}"'
    elif name and name.strip() and name.strip() != "Last, First":
        query = f'metadata.creators.person_or_org.name:"{name.strip()}"'
    else:
        raise ValueError("Set a real ORCID or AUTHOR_NAME at the top of the script.")

    params = {
        "q": query,
        "size": 25,          # Zenodo API max page size for public requests
        "sort": "mostrecent",
    }

    headers = {"User-Agent": "ZenodoToGitHubScript/1.0"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    all_records = []
    page = 1

    while True:
        params["page"] = page
        response = requests.get(base_url, params=params, headers=headers)
        if not response.ok:
            print(f"Zenodo API Error ({response.status_code}): {response.text}")
            response.raise_for_status()

        data = response.json()
        hits = data.get("hits", {}).get("hits", [])
        if not hits:
            break

        all_records.extend(hits)

        total = data.get("hits", {}).get("total", 0)
        if isinstance(total, dict):
            total = total.get("value", 0)

        if len(all_records) >= total:
            break
        page += 1

    return all_records


def generate_outputs(records):
    markdown_lines = ["# Zenodo Contributions\n"]
    structured_data = []

    for rec in records:
        meta = rec.get("metadata", {})
        title = meta.get("title", "Untitled")

        doi = (
            rec.get("doi")
            or rec.get("pids", {}).get("doi", {}).get("identifier")
            or "No DOI"
        )
        doi_url = (
            f"https://doi.org/{doi}"
            if doi != "No DOI"
            else rec.get("links", {}).get("self_html", "")
        )
        pub_date = meta.get("publication_date", "Unknown date")

        res_type_raw = meta.get("resource_type", {}).get("title", "Resource")
        if isinstance(res_type_raw, dict):
            res_type = res_type_raw.get("en") or next(iter(res_type_raw.values()), "Resource")
        else:
            res_type = res_type_raw

        badge_url = f"https://zenodo.org/badge/DOI/{urllib.parse.quote(doi)}.svg"

        structured_data.append({
            "title": title,
            "doi": doi,
            "url": doi_url,
            "publication_date": pub_date,
            "type": res_type,
        })

        markdown_lines.append(f"### {title}")
        markdown_lines.append(f"- **Type:** {res_type} | **Published:** {pub_date}")
        if doi != "No DOI":
            markdown_lines.append(f"- **DOI:** [![DOI]({badge_url})]({doi_url})\n")
        else:
            markdown_lines.append(f"- **Link:** {doi_url}\n")

    with open("zenodo_contributions.md", "w", encoding="utf-8") as md_file:
        md_file.write("\n".join(markdown_lines))

    with open("zenodo_contributions.json", "w", encoding="utf-8") as json_file:
        json.dump(structured_data, json_file, indent=2, ensure_ascii=False)

    print(f"Success! Found {len(records)} records.")
    print("Saved to 'zenodo_contributions.md' and 'zenodo_contributions.json'.")


if __name__ == "__main__":
    records = fetch_zenodo_records(orcid=ORCID, name=AUTHOR_NAME, token=ACCESS_TOKEN)
    generate_outputs(records)
