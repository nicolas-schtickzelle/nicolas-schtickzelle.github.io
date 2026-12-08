"""Small helper for OpenAlex requests, shared by the monthly scripts.

- Adds the free OpenAlex API key from the environment variable OPENALEX_API_KEY
  when it is set (in GitHub Actions: the repository secret of the same name).
  Without a key, OpenAlex counts requests per internet address, and GitHub's
  shared machines often run out of the keyless daily allowance (HTTP 429).
- Retries a few times on 429 and server errors, waiting as OpenAlex asks.
"""

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.openalex.org/works"
MAILTO = "nicolas-schtickzelle@users.noreply.github.com"


def get_works(params, tries=5):
    params = dict(params, mailto=MAILTO)
    key = os.environ.get("OPENALEX_API_KEY", "").strip()
    if key:
        params["api_key"] = key
    url = f"{API}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": f"nicolas-schtickzelle.github.io (mailto:{MAILTO})"})
    for attempt in range(1, tries + 1):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == tries:
                if e.code == 429 and not key:
                    print("OpenAlex refused the request (429). Add a free API key as the "
                          "repository secret OPENALEX_API_KEY (openalex.org/signup).")
                raise
            wait = e.headers.get("Retry-After")
            wait = float(wait) if wait and wait.replace(".", "", 1).isdigit() else 5 * attempt
            print(f"OpenAlex HTTP {e.code}, retrying in {wait:.0f} s ({attempt}/{tries - 1})")
            time.sleep(min(wait, 120))
