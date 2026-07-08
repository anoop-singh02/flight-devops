"""Shared pytest fixtures.

The Lambda handlers create their boto3 clients and read environment variables
at *import* time, so every test spins up mocked AWS resources first, sets the
env, and then imports the handler fresh inside the moto context.
"""

import importlib.util
import os

import boto3
import pytest
from moto import mock_aws

REGION = "ca-central-1"
TABLE_NAME = "flight_status"
SRC = os.path.join(os.path.dirname(os.path.dirname(__file__)), "src")


@pytest.fixture
def aws(monkeypatch):
    """Start moto, create the table + SNS topic, and yield handles."""
    monkeypatch.setenv("AWS_DEFAULT_REGION", REGION)
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")

    with mock_aws():
        ddb = boto3.resource("dynamodb", region_name=REGION)
        table = ddb.create_table(
            TableName=TABLE_NAME,
            KeySchema=[
                {"AttributeName": "FlightId", "KeyType": "HASH"},
                {"AttributeName": "Timestamp", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "FlightId", "AttributeType": "S"},
                {"AttributeName": "Timestamp", "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        table.wait_until_exists()

        sns = boto3.client("sns", region_name=REGION)
        topic_arn = sns.create_topic(Name="flight_status_alerts")["TopicArn"]

        monkeypatch.setenv("TABLE_NAME", TABLE_NAME)
        monkeypatch.setenv("TOPIC_ARN", topic_arn)

        yield {"table": table, "sns": sns, "topic_arn": topic_arn}


def load_handler(name):
    """Load src/<name>/handler.py as a uniquely named module.

    Imported fresh on each call so it binds to the boto3 clients created inside
    the currently-active moto context (and picks up the test's env vars).
    """
    path = os.path.join(SRC, name, "handler.py")
    spec = importlib.util.spec_from_file_location(f"{name}_handler", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
