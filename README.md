# ✈️ Flight DevOps — Serverless Flight-Status Tracker & Alerting

A production-style, fully serverless application on AWS that polls flight
statuses on a schedule, stores every change, and e-mails subscribers the moment
a flight they care about is delayed, cancelled, or re-gated. The entire stack is
defined as **Infrastructure as Code (Terraform)** and ships through a
**GitHub Actions CI/CD pipeline** that authenticates to AWS with short-lived
**OIDC** credentials — no long-lived cloud keys anywhere.

> Built to demonstrate end-to-end cloud/DevOps skills: IaC, serverless event
> architecture, least-privilege IAM, secure CI/CD, and cost governance.

---

## Architecture

```mermaid
flowchart LR
    EB[EventBridge<br/>rate 5 min] --> P[Lambda: poller]
    P -->|put items| D[(DynamoDB<br/>flight_status)]
    P -->|status changed| SNS[SNS topic<br/>flight_status_alerts]
    SNS -->|filtered by FlightId| EM[📧 Subscriber e-mail]

    U[Browser / static site] -->|GET /flights| G[API Gateway HTTP API]
    U -->|POST /subscribe| G
    G --> A[Lambda: api reader]
    G --> S[Lambda: subscribe]
    A -->|scan| D
    S -->|subscribe w/ filter policy| SNS
```

**How it works**

1. **EventBridge** invokes the **poller** Lambda every 5 minutes.
2. The poller reads the previous snapshot from **DynamoDB**, fetches current
   statuses, writes fresh rows, and **publishes to SNS** for any flight whose
   status changed.
3. **SNS subscription filter policies** ensure each subscriber is only e-mailed
   about the specific `FlightId` they signed up for.
4. A browser hits the **API Gateway HTTP API**: `GET /flights` returns the
   latest board (reader Lambda → DynamoDB scan); `POST /subscribe` registers an
   e-mail (subscribe Lambda → SNS).

---

## Tech stack

| Layer            | Technology                                                    |
| ---------------- | ------------------------------------------------------------- |
| Compute          | AWS Lambda (Python 3.11)                                       |
| Data             | Amazon DynamoDB (on-demand, `FlightId` + `Timestamp` key)     |
| Messaging        | Amazon SNS (e-mail, per-subscriber filter policies)           |
| API              | Amazon API Gateway (HTTP API v2) with CORS                    |
| Scheduling       | Amazon EventBridge (rate rule)                                |
| IaC              | Terraform ≥ 1.8, AWS provider ~> 5.50, S3 + DynamoDB backend  |
| CI/CD            | GitHub Actions with AWS OIDC (no static credentials)          |
| Frontend         | Static single-page board (`web/index.html`, vanilla JS)       |
| Cost governance  | AWS Budgets ($5) + Cost Anomaly Detection                     |

---

## Project structure

```
flight-devops/
├── infra/                 # Terraform — one file per concern
│   ├── provider.tf        # AWS provider / region (ca-central-1)
│   ├── versions.tf        # Terraform & provider version pins
│   ├── backend.tf         # Remote state (S3 + DynamoDB lock table)
│   ├── dynamodb.tf        # flight_status table
│   ├── lambda.tf          # Poller Lambda + IAM (DynamoDB, SNS, logs)
│   ├── schedule.tf        # EventBridge 5-minute rule + invoke permission
│   ├── alerts.tf          # SNS topic + subscribe Lambda + IAM
│   ├── api.tf             # HTTP API, reader Lambda, routes, CORS
│   └── outputs.tf         # Handy outputs (table name, ARNs, API URL)
├── src/
│   ├── poller/handler.py    # Scheduled poller → DynamoDB + SNS
│   ├── api/handler.py       # GET /flights reader
│   └── subscribe/handler.py # POST /subscribe → SNS filtered subscription
├── web/index.html         # Static status board + subscribe form
├── .github/workflows/
│   └── deploy.yml         # OIDC-authenticated Terraform apply on push to main
└── PROJECT_LOG.md         # Running build log
```

---

## Getting started

### Prerequisites

- An AWS account and the [AWS CLI](https://aws.amazon.com/cli/) configured
- [Terraform](https://developer.hashicorp.com/terraform/downloads) ≥ 1.8
- An S3 bucket and a DynamoDB lock table for remote state (see `backend.tf`)

### Deploy

```bash
cd infra
terraform init
terraform plan
terraform apply
```

Terraform packages each Lambda's source directory into a zip and deploys the
whole stack. When it finishes, grab the API URL:

```bash
terraform output api_base_url
```

### Try it

Open `web/index.html` in a browser, paste the API URL into the field at the
top, and you'll see the live board (populated within 5 minutes of the first
poll) and a form to subscribe to a flight. Confirm the SNS e-mail AWS sends
you, then wait for that flight's status to change.

Or hit the API directly:

```bash
curl "$(terraform output -raw api_base_url)/flights"

curl -X POST "$(terraform output -raw api_base_url)/subscribe" \
  -H 'content-type: application/json' \
  -d '{"flightId":"AC101","email":"you@example.com"}'
```

---

## CI/CD

`.github/workflows/deploy.yml` runs on every push to `main`:

1. Assumes an AWS IAM role via **OpenID Connect** — GitHub mints a short-lived
   token, so there are **no AWS secrets stored in the repo**.
2. Runs `terraform init` and `terraform apply` against the remote S3 backend.

The only repository secret required is `AWS_ACCOUNT_ID`; the trust relationship
lives in the `GitHubActionsDeployRole` IAM role in AWS.

---

## Security & cost notes

- **Least-privilege IAM** — each Lambda has its own role scoped to exactly the
  actions it needs (the poller can `Scan`/`PutItem` on one table and `Publish`
  to one topic; the reader can only `Scan`; the subscribe function can only
  `Subscribe`).
- **No long-lived cloud credentials** — deploys use OIDC federation.
- **DynamoDB on-demand billing** — pay-per-request, no idle capacity cost.
- **Cost guardrails** — a $5 AWS Budget and Cost Anomaly Detection are enabled
  on the account so the project can't quietly run up a bill.

---

## Going live with real data

The poller ships with a simulated flight feed (`sample_flights()` in
`src/poller/handler.py`) so the project runs end-to-end with no paid API key.
To use real data, replace that single function with a call to a provider such
as AviationStack, FlightAware, or OpenSky — the return contract is a list of
dicts each containing at least `FlightId` and `Status`.

---

## License

Released under the [MIT License](LICENSE).
