import base64
import requests
import time
import random
from typing import Any, Optional

class JiraClient:
    def __init__(self, base_url: str, email: str, api_token: str):
        self.base_url = base_url.rstrip("/")
        token = base64.b64encode(f"{email}:{api_token}".encode()).decode()
        self.headers = {
            "Authorization": f"Basic {token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    def search_issues_jql(
        self,
        jql: str,
        next_page_token: Optional[str] = None,
        max_results: int = 100,
        fields: Optional[list[str]] = None,
        expand: Optional[list[str]] = None,
    ) -> dict[str, Any]:
        url = f"{self.base_url}/rest/api/3/search/jql"

        payload: dict[str, Any] = {
            "jql": jql,
            "maxResults": max_results,
        }

        if next_page_token:
            payload["nextPageToken"] = next_page_token

        if fields is not None:
            payload["fields"] = fields

        if expand is not None:
            payload["expand"] = expand

        r = requests.post(url, headers=self.headers, json=payload, timeout=60)
        r.raise_for_status()
        return r.json()

    def get_issue_with_changelog(self, issue_key: str) -> dict[str, Any]:
        url = f"{self.base_url}/rest/api/3/issue/{issue_key}"
        params = {
            "expand": "changelog",
            "fields": "summary,issuetype,status,created,updated,assignee,labels,project",
        }
        r = requests.get(url, headers=self.headers, params=params, timeout=60)
        r.raise_for_status()
        return r.json()
    

    def _sleep_from_headers(resp: requests.Response, attempt: int) -> None:
        ra = resp.headers.get("Retry-After")
        if ra:
            time.sleep(float(ra))
            return
        # fallback: exponential backoff + jitter
        time.sleep(min(60, (2 ** attempt) + random.random()))

    def _request_with_retry(method, url, *, headers, json=None, params=None, timeout=60, max_retries=8):
        for attempt in range(max_retries):
            resp = requests.request(method, url, headers=headers, json=json, params=params, timeout=timeout)

            if resp.status_code == 429:
                _sleep_from_headers(resp, attempt)
                continue

            # 5xx: retry também
            if 500 <= resp.status_code < 600:
                time.sleep(min(60, (2 ** attempt) + random.random()))
                continue
                
            resp.raise_for_status()
            return resp

        resp.raise_for_status()