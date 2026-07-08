"""Tests for the scheduled poller Lambda."""

from conftest import load_handler


def test_poller_writes_rows_for_every_flight(aws):
    poller = load_handler("poller")

    result = poller.handler({}, None)

    assert result["polled"] == len(poller.FLEET)
    items = aws["table"].scan()["Items"]
    assert {i["FlightId"] for i in items} == set(poller.FLEET)
    for item in items:
        assert "Timestamp" in item and "Status" in item


def test_poller_publishes_only_on_status_change(aws, monkeypatch):
    poller = load_handler("poller")

    # Seed a known previous snapshot: one flight that will change, one that won't.
    aws["table"].put_item(
        Item={"FlightId": "AC101", "Timestamp": "2025-01-01T00:00:00", "Status": "On Time"}
    )
    aws["table"].put_item(
        Item={"FlightId": "AC204", "Timestamp": "2025-01-01T00:00:00", "Status": "Delayed"}
    )

    # Force a deterministic feed: AC101 changes, AC204 stays the same.
    monkeypatch.setattr(
        poller,
        "sample_flights",
        lambda: [
            {"FlightId": "AC101", "Status": "Cancelled"},
            {"FlightId": "AC204", "Status": "Delayed"},
        ],
    )

    published = []
    original_publish = poller.SNS.publish

    def spy(**kwargs):
        published.append(kwargs)
        return original_publish(**kwargs)

    monkeypatch.setattr(poller.SNS, "publish", spy)

    result = poller.handler({}, None)

    assert result["changed"] == 1
    assert len(published) == 1
    assert published[0]["MessageAttributes"]["FlightId"]["StringValue"] == "AC101"


def test_sample_flights_contract(aws):
    poller = load_handler("poller")
    flights = poller.sample_flights()
    assert len(flights) == len(poller.FLEET)
    for f in flights:
        assert f["FlightId"] in poller.FLEET
        assert f["Status"] in poller.STATUSES
