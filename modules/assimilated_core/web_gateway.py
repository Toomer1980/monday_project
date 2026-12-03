import os
import json
import requests

class AcademicCorporateGateway:
    def __init__(self):
        self.arxiv_api = "http://export.arxiv.org/api/query?search_query=cat:cs.AI&max_results=5"

    def fetch_academic_feed(self):
        """Fetches latest AI preprints from open university repositories (arXiv)."""
        try:
            response = requests.get(self.arxiv_api, timeout=5)
            if response.status_code == 200:
                return {"status": "success", "source": "arXiv_Open_Grid", "data_snippet": response.text[:300]}
        except Exception as e:
            return {"status": "offline", "error": str(e)}
        return {"status": "no_response"}
