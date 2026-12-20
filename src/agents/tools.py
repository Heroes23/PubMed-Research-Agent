# Importing Libraries
import json
import xml.etree.ElementTree as ET
from urllib.parse import urlencode
from urllib.request import urlopen

from langchain_core.tools import tool

# Base URL shared by both tools
BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"


# Creating a search_pubmed tool
@tool
def search_pubmed(query: str) -> list[str]:
    """Search PubMed and return up to five matching article IDs (PMIDs)."""
    params = {"db": "pubmed", "term": query, "retmode": "json",
              "retmax": 5, "sort": "relevance"}
    url = f"{BASE_URL}/esearch.fcgi?{urlencode(params)}"

    with urlopen(url, timeout=30) as response:
        data = json.load(response)

    return data["esearchresult"]["idlist"]


# Creating a get_abstract tool
@tool
def get_abstract(pmid: str) -> dict:
    """Get the title and abstract of one PubMed article by its PMID."""
    params = {"db": "pubmed", "id": pmid, "retmode": "xml"}
    url = f"{BASE_URL}/efetch.fcgi?{urlencode(params)}"

    with urlopen(url, timeout=30) as response:
        root = ET.fromstring(response.read())

    article = root.find(".//PubmedArticle/MedlineCitation/Article")
    if article is None:
        return {"pmid": pmid, "found": False}

    title = article.find("ArticleTitle")
    parts = []

    for section in article.findall("Abstract/AbstractText"):
        label = section.get("Label")
        text = "".join(section.itertext()).strip()
        parts.append(f"{label}: {text}" if label else text)

    return {
        "pmid": pmid,
        "found": True,
        "title": "".join(title.itertext()) if title is not None else None,
        "abstract": "\n".join(parts) or None,
    }


if __name__ == "__main__":
    pmids = search_pubmed.invoke({"query": "telehealth hypertension management"})
    print(pmids)

    if pmids:
        result = get_abstract.invoke({"pmid": pmids[0]})
        print(json.dumps(result, indent=2))