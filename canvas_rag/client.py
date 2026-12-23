import requests

class CanvasClient:
    def __init__(
        self, 
        base_url, 
        token
    ):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers["Authorization"] = f"Bearer {token}"

    def _request(self, url, params=None):
        response = self.session.get(url, params=params)

        if response.status_code == 401:
            raise RuntimeError("Invalid Canvas token")
        response.raise_for_status()

        return response

    def get(self, path, **params):
        """GET one resource and return the decoded JSON."""
        url = f"{self.base_url}{path}"
        response = self._request(url, params)
        
    
        return response.json()



    def get_all(self, path, per_page=100, **params):
        """GET a list endpoint and follow every `next` link in the Link header."""
        url = f"{self.base_url}{path}"
        params = {**params, "per_page": per_page}
        items = []
        while url:
            response = self._request(url, params)
            items.extend(response.json())
            url = response.links.get("next", {}).get("url")
            params = None  # the next link already carries the query string
        return items

    