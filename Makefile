.PHONY: help install test fmt validate plan apply clean

help:            ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}'

install:         ## Install Python dev dependencies
	pip install -r requirements-dev.txt

test:            ## Run the unit tests (mocked AWS via moto)
	pytest

fmt:             ## Format Terraform
	terraform -chdir=infra fmt

validate:        ## Terraform format check + validate
	terraform -chdir=infra fmt -check
	terraform -chdir=infra init -backend=false
	terraform -chdir=infra validate

plan:            ## Terraform plan
	terraform -chdir=infra plan

apply:           ## Terraform apply
	terraform -chdir=infra apply

clean:           ## Remove local build artifacts
	rm -f infra/*.zip
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
