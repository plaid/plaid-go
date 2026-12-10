# Contributing

Instructions for contributing to [plaid-go][1]. A go client library for the [Plaid API][2]. This library is fully generated from the [Plaid OpenAPI spec][3]. 

This library cannot directly accept PRs from the public as it is generated from internal Plaid sources on the internal Plaid GitHub instance and any changes made directly to this repo will be overwritten. If you submit a PR and it is accepted, a member of Plaid engineering will copy and paste your change into the upstream, internal version of this repo rather than merging your PR. Plaid employees should make any changes on the internal Plaid GitHub and not on the public repo. 

## Running Tests

The tests run against a local [WireMock](https://wiremock.org/) server that returns canned Plaid API responses, so they don't need Plaid credentials. You need Go 1.21 or later and Docker.

1. Start WireMock and point the tests at it:

   ```sh
   docker compose -f wiremock/docker-compose.test.yml up -d --wait
   export WIREMOCK_URL=http://localhost:$(docker compose -f wiremock/docker-compose.test.yml port wiremock 8080 | cut -d: -f2)
   ```

2. Run the tests with `go test ./...`.
3. Stop WireMock with `docker compose -f wiremock/docker-compose.test.yml down`.

If you wish to run a single test, start WireMock as above, then run:

```sh
go test -v ./... -run TESTNAME
```

Each test checks how many requests WireMock received for it, so a test fails if it runs a second time against the same WireMock server. Before you rerun, clear WireMock's request log with `curl -X DELETE $WIREMOCK_URL/__admin/requests`, or restart WireMock.

[1]: https://github.com/plaid/plaid-go
[2]: https://plaid.com
[3]: https://github.com/plaid/plaid-openapi

## Release Automation

Maintainers can verify the latest signed Go SDK candidate from `plaid/plaid-openapi` by running the **Review a generated Go SDK candidate** workflow from `master`. Leave `open_pr` off to check the signed manifest and generated patch without writing, or set `open_pr` to open the candidate PR when `SDK_OPEN_CANDIDATES=true`.

Non-breaking minor candidates open ready for auto-merge when `SDK_AUTOMERGE_ENABLED=true`; breaking changes and major bumps stay as drafts for human review. The **Auto-merge a verified Go SDK candidate** workflow verifies the signed manifest, exact PR patch, passing CircleCI build, no human changes-requested review, strict branch protection, and active PR-only bypass ruleset before merging with the separate merge App.

After merge, the tag workflow verifies the source patch, CI, approval (or verified non-breaking auto-merge), and exact merged commit before pushing a signed `v<version>` tag. Keep all private keys as environment-only secrets (never repository secrets); the caller passes them explicitly by name only because GitHub Actions requires named passthrough across reusable workflows. See the [signing controls](https://github.com/plaid/plaid-openapi/blob/5f9054ce8ff3d519cf3354842a63b3d482c608d2/pipeline/candidates/tag/README.md) for details.
