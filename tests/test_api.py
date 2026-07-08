"""Tests for the GET /flights reader Lambda."""

import json

from conftest import load_handler


def test_reader_returns_rows(aws):
    aws["table"].put_item(
        Item={"FlightId": "AC101", "Timestamp": "2025-01-01T00:00:00", "Status": "On Time"}
    )
    api = load_handler("api")

    resp = api.handler({}, None)

    assert resp["statusCode"] == 200
    assert resp["headers"]["Access-Control-Allow-Origin"] == "*"
    body = json.loads(resp["body"])
    assert body[0]["FlightId"] == "AC101"


def test_reader_empty_table(aws):
    api = load_handler("api")
    resp = api.handler({}, None)
    assert resp["statusCode"] == 200
    assert json.loads(resp["body"]) == []
