# Project Log

A running build log for the Flight DevOps project. See [README.md](README.md)
for the architecture and usage.

## 2025-07-22
- Enabled cost guardrails (AWS Budget $5, Cost Anomaly Detection $1).
- Installed local toolchain; configured IAM user `anoop-dev-cli`.
- Created the repository `flight-devops`.
- Added the Terraform scaffold: `versions.tf`, `provider.tf`.

## 2025-07-23
- CI/CD: first OIDC pipeline run (empty Terraform plan).
- Added the DynamoDB table `flight_status`.
- Added the poller Lambda stub + IAM role.
- Added the HTTP API + reader Lambda.

## 2025-07-24
- Added SNS e-mail alerts, the `/subscribe` endpoint, and poller publish-on-change.
- Enabled CORS on the API and Lambdas so the static site can call it.

## 2025-07-25
- Cleanup pass: fixed the poller IAM policy (added `dynamodb:Scan` + `sns:Publish`),
  removed a duplicate Lambda env var, and wired `POST /subscribe` to the
  subscribe Lambda (previously unreachable behind the `$default` route).
- Implemented a runnable simulated flight feed in the poller.
- Added a static status-board frontend, a full README, and an MIT license.
