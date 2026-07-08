"""Tests for the POST /subscribe Lambda."""

import json

from conftest import load_handler


def test_subscribe_requires_flightid_and_email(aws):
    subscribe = load_handler("subscribe")

    resp = subscribe.handler({"body": json.dumps({"flightId": "AC101"})}, None)

    assert resp["statusCode"] == 400
    assert "required" in json.loads(resp["body"])["error"]


def test_subscribe_creates_filtered_subscription(aws):
    subscribe = load_handler("subscribe")

    resp = subscribe.handler(
        {"body": json.dumps({"flightId": "AC101", "email": "you@example.com"})}, None
    )

    assert resp["statusCode"] == 200
    subs = aws["sns"].list_subscriptions_by_topic(TopicArn=aws["topic_arn"])["Subscriptions"]
    assert any(s["Protocol"] == "email" and s["Endpoint"] == "you@example.com" for s in subs)


def test_subscribe_handles_empty_body(aws):
    subscribe = load_handler("subscribe")
    resp = subscribe.handler({}, None)
    assert resp["statusCode"] == 400
