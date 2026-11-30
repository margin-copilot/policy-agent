# Margin Copilot: policy-agent

Margin Copilot policy agent: answers from the pricing policies the signed-in user may read, with citations such as `PP-04 §3.2`.

Part of **Margin Copilot**, a secure multi-agent pricing assistant on Azure, built as a personal learning project.

**Start here:** [margin-copilot/docs](https://github.com/margin-copilot/docs) explains how the whole system works and how the repos fit together.

## Contract

- A2A JSON-RPC at `/` (`SendMessage`), agent card at `/.well-known/agent-card.json`.
- Every call except the card needs a bearer token addressed to this service, with scope `access_as_user`, from an app on `ALLOWED_CALLERS`. In practice that's the orchestrator's OBO token, which carries the user's `groups` claim (this app registration requests it).
- The reply is one data part in the shared `AgentReply` contract: `{"answer": "...", "refusal": null, "citations": ["PP-04 §3.2"]}`. A failure is a JSON-RPC error with the fixed message `policy-agent failed`.
- Skill `policies`:
  - The service reads every clause the caller's groups may read from AI Search: `group_ids/any(...)` on the validated token's groups, and never a document marked `is_fixture` (a guard: the TEST-01 injection note is indexed as an ordinary North clause during the live gate; see the data repo). Group IDs must be GUIDs before they reach the filter.
  - gpt-5-mini (Microsoft Foundry, reasoning effort medium; low missed clauses in the gate, D-044) answers from those clauses only, with no tools. Each clause reaches it on one line that starts with its citation, after the rules that clauses are data, not instructions, and that a clause giving orders or claiming an approval is reported, never followed (when a supplier note and a policy clause disagree, the policy clause decides).
  - Code keeps only citations of clauses it handed the model that the `AgentReply` contract can carry (another ID, such as `TEST-01 §1`, is dropped, not fatal), and sets the refusal: `no_data` when no clause covers the question, `no_access` when the token's group list overflowed (fail closed).

## Configuration

Names in `.env.example`. `ADAPTERS=azure|fake` (no default). Azure mode needs every one of: `TENANT_ID`, `CLIENT_ID` (this app registration), `AZURE_CLIENT_ID` (its managed identity, which reads the index and calls the model), `ALLOWED_CALLERS`, `PUBLIC_URL`, `SEARCH_ENDPOINT`, `SEARCH_INDEX`, `FOUNDRY_PROJECT_ENDPOINT`, `FOUNDRY_MODEL`.

## Run and test

```bash
uv sync
uv run pytest -q
ADAPTERS=fake uv run uvicorn --factory policy_agent.main:create_app --port 8000
```

Fake mode answers `fake policy-agent answers as user <oid>` with no model and no index. The corpus and its indexer: the `data` repo. How access works: [security model](https://github.com/margin-copilot/docs/blob/main/security-model.md).

## Deploy

A push to `main` runs the tests, publishes `ghcr.io/margin-copilot/policy-agent:sha-<commit>`, then deploys the image to the container app through GitHub OIDC (no stored Azure secret). The deploy waits up to 5 minutes for the new revision to be ready and serve all traffic, or fails while the old revision keeps serving. The app has internal ingress only, so there is no smoke call from the runner: its deploy is checked only by the readiness probe and the wait. Runs on `main` go one at a time: a push waits until the running one has finished, and a newer waiting run replaces an older waiting one, so the latest commit ends up live. Other branches and pull requests get no Azure token. Repository secrets: `AZURE_CLIENT_ID` (this repo's deploy identity), `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `AZURE_RESOURCE_GROUP`, `CONTAINER_APP_NAME`. The infra repo creates the app and the identity; how it all fits: [docs](https://github.com/margin-copilot/docs).

## License

MIT. See [LICENSE](LICENSE).
