"""
Minimal GitHub client for the submit service.

Authenticates as a GitHub App (preferred: short-lived tokens, issues appear as the bot)
or with a static token (for local tests). Only the calls the service needs are implemented.
"""

import base64
import logging
import threading
import time
from datetime import datetime

import jwt
import requests

log = logging.getLogger(__name__)

API = "https://api.github.com"


class GitHubError(Exception):
    pass


class GitHub:
    def __init__(self, repo, app_id=None, private_key=None, token=None, session=None):
        if not token and not (app_id and private_key):
            raise ValueError("GitHub: either token or app_id and private_key are required")
        self.repo = repo
        self.app_id = app_id
        self.private_key = private_key
        self.static_token = token
        self.session = session or requests.Session()
        self._lock = threading.Lock()
        self._token = None
        self._token_expires = 0

    # --- authentication -------------------------------------------------

    def _app_jwt(self):
        now = int(time.time())
        payload = {"iat": now - 60, "exp": now + 9 * 60, "iss": str(self.app_id)}
        return jwt.encode(payload, self.private_key, algorithm="RS256")

    def _installation_token(self):
        with self._lock:
            if self._token and time.time() < self._token_expires - 120:
                return self._token
            headers = {
                "Authorization": f"Bearer {self._app_jwt()}",
                "Accept": "application/vnd.github+json",
            }
            r = self.session.get(f"{API}/repos/{self.repo}/installation", headers=headers, timeout=20)
            self._check(r)
            installation_id = r.json()["id"]
            r = self.session.post(
                f"{API}/app/installations/{installation_id}/access_tokens", headers=headers, timeout=20
            )
            self._check(r)
            data = r.json()
            self._token = data["token"]
            expires = datetime.fromisoformat(data["expires_at"].replace("Z", "+00:00"))
            self._token_expires = expires.timestamp()
            return self._token

    def _auth_token(self):
        return self.static_token or self._installation_token()

    # --- requests -------------------------------------------------------

    @staticmethod
    def _check(r):
        if r.status_code >= 400:
            raise GitHubError(f"GitHub API {r.request.method} {r.url}: {r.status_code} {r.text[:500]}")

    def request(self, method, path, **kwargs):
        headers = {
            "Authorization": f"Bearer {self._auth_token()}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        r = self.session.request(method, f"{API}{path}", headers=headers, timeout=30, **kwargs)
        return r

    # --- operations -----------------------------------------------------

    def create_issue(self, title, body, labels=()):
        r = self.request(
            "POST", f"/repos/{self.repo}/issues",
            json={"title": title, "body": body, "labels": list(labels)},
        )
        self._check(r)
        data = r.json()
        return {"number": data["number"], "url": data["html_url"]}

    def ensure_orphan_branch(self, branch, readme):
        """
        Create `branch` as an orphan branch (no shared history with main) if it does not exist.
        Used to store uploaded source files: the branch is never merged.
        """
        r = self.request("GET", f"/repos/{self.repo}/git/ref/heads/{branch}")
        if r.status_code == 200:
            return
        if r.status_code != 404:
            self._check(r)
        r = self.request("POST", f"/repos/{self.repo}/git/trees", json={
            "tree": [{"path": "README.md", "mode": "100644", "type": "blob", "content": readme}],
        })
        self._check(r)
        tree = r.json()["sha"]
        r = self.request("POST", f"/repos/{self.repo}/git/commits", json={
            "message": f"Branch {branch} für Uploads anlegen", "tree": tree, "parents": [],
        })
        self._check(r)
        commit = r.json()["sha"]
        r = self.request("POST", f"/repos/{self.repo}/git/refs", json={
            "ref": f"refs/heads/{branch}", "sha": commit,
        })
        # created concurrently by another request: fine
        if r.status_code == 422 and "already exists" in r.text:
            return
        self._check(r)

    def upload_file(self, branch, path, content, message):
        r = self.request("PUT", f"/repos/{self.repo}/contents/{path}", json={
            "message": message,
            "content": base64.b64encode(content).decode("ascii"),
            "branch": branch,
        })
        self._check(r)
        return r.json()["content"]["html_url"]


class DryRunGitHub:
    """Logs instead of writing to GitHub (local development, no credentials)."""

    def __init__(self, repo):
        self.repo = repo
        self.issues = []
        self.files = []

    def create_issue(self, title, body, labels=()):
        self.issues.append({"title": title, "body": body, "labels": list(labels)})
        log.info("DRY RUN: issue %r (labels %s)\n%s", title, list(labels), body)
        return {"number": 0, "url": f"https://github.com/{self.repo}/issues/new"}

    def ensure_orphan_branch(self, branch, readme):
        pass

    def upload_file(self, branch, path, content, message):
        self.files.append({"branch": branch, "path": path, "size": len(content)})
        log.info("DRY RUN: upload %s (%d bytes) to %s", path, len(content), branch)
        return f"https://github.com/{self.repo}/blob/{branch}/{path}"
