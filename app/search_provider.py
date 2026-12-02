
from urllib.parse import quote


class SearchProvider:

    def search(self, query: str) -> list[dict]:
        raise NotImplementedError


class MockSearchProvider(SearchProvider):

    def search(self, query: str) -> list[dict]:
        encoded_query = quote(query, safe="")

        return [{
            "title": f"Mock result for {query}",
            "url": f"https://example.com/search?q={encoded_query}",
            "snippet": f"Mock search snippet about {query}",
            "content": f"Mock page content about {query}"
        }]
