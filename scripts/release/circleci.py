"""Verify the latest upstream CircleCI job for a Go SDK candidate."""

from contextlib import closing
from http.client import HTTPSConnection, HTTPException
from urllib.parse import quote

from policy import ReleaseError, hex_value, parse_json, require


def verify_build(branch, head):
    """Require CircleCI's latest job on this branch to have built the exact head."""
    require(isinstance(branch, str) and branch not in ("", ".", ".."), "Missing CircleCI branch")
    hex_value(head, 40, "CircleCI candidate commit")
    limit = 1024 * 1024

    def fetch_json(path):
        try:
            with closing(HTTPSConnection("circleci.com", timeout=10)) as connection:
                connection.request("GET", path, headers={"Accept": "application/json", "Cache-Control": "no-cache"})
                response = connection.getresponse()
                require(response.status == 200, f"CircleCI returned HTTP {response.status}")
                payload = response.read(limit + 1)
                require(len(payload) <= limit, "CircleCI job response is too large")
                return parse_json(payload)
        except (HTTPException, OSError, ValueError, RecursionError) as exc:
            raise ReleaseError("Could not read the latest CircleCI job") from exc

    def matches_required_build(entry):
        if not isinstance(entry, dict):
            return False
        workflow = entry.get("workflows")
        return isinstance(workflow, dict) and workflow.get("workflow_name") == "build" and workflow.get("job_name") == "build"

    def check_clean_build(entry):
        require(entry.get("vcs_url") == "https://github.com/plaid/plaid-go" and
                entry.get("branch") == branch and entry.get("vcs_revision") == head,
                "Latest CircleCI job does not match the repository, branch and commit")
        require(entry.get("vcs_tag") is None and entry.get("build_parameters") == {} and entry.get("ssh_users") == [],
                "CircleCI build was not a normal VCS-triggered branch job")

    # Fetch recent branch jobs so adding another job (e.g. lint) doesn't hide build/build,
    # while still taking the newest build/build so a newer failure supersedes an older success.
    path = f"/api/v1.1/project/github/plaid/plaid-go/tree/{quote(branch, safe='')}?limit=20"
    jobs = fetch_json(path)
    require(isinstance(jobs, list) and len(jobs) >= 1 and all(isinstance(j, dict) for j in jobs),
            "CircleCI has no confirmed latest job for this branch")
    job = next((j for j in jobs if matches_required_build(j)), None)
    require(job is not None, "Latest CircleCI job is not the required build")
    check_clean_build(job)
    why = job.get("why")
    if why == "retry":
        by_num = {j.get("build_num"): j for j in jobs if isinstance(j.get("build_num"), int)}
        cur, seen = job, set()
        while cur.get("why") == "retry":
            parent_num = cur.get("retry_of")
            require(isinstance(parent_num, int) and parent_num > 0 and parent_num not in seen and len(seen) < 10,
                    "CircleCI build was not a normal VCS-triggered branch job")
            seen.add(parent_num)
            cur = by_num.get(parent_num)
            if cur is None:
                cur = fetch_json(f"/api/v1.1/project/github/plaid/plaid-go/{parent_num}")
            require(matches_required_build(cur), "Rerun parent is not the required build")
            check_clean_build(cur)
        require(cur.get("why") == "github", "CircleCI build was not a normal VCS-triggered branch job")
    else:
        require(why == "github", "CircleCI build was not a normal VCS-triggered branch job")
    require(job.get("lifecycle") == "finished" and job.get("status") == "success" and
            job.get("outcome") == "success", "Latest CircleCI build has not succeeded")
