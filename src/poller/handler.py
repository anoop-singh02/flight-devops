"""Flight-status poller.

Runs on a 5-minute EventBridge schedule. On each run it:

  1. Fetches the current status of a small fleet of flights.
  2. Compares each flight against the previous snapshot stored in DynamoDB.
  3. Writes the fresh rows back to DynamoDB.
  4. Publishes an SNS notification for every flight whose status changed,
     so that subscribers filtered on that FlightId get an e-mail.

The upstream flight feed is simulated by ``sample_flights()`` so the project
is fully runnable without a paid aviation API key. Swap that one function for
a real provider (AviationStack, FlightAware, OpenSky, ...) to go live.
"""

import os
import json
import random
import datetime
from decimal import Decimal

import boto3

DDB = boto3.resource("dynamodb")
TABLE = DDB.Table(os.environ["TABLE_NAME"])
SNS = boto3.client("sns")
TOPIC = os.environ["TOPIC_ARN"]

# A tiny fixed fleet so the demo data is stable across runs.
FLEET = ["AC101", "AC204", "WS330", "DL555", "UA742"]
STATUSES = ["On Time", "Delayed", "Boarding", "Departed", "Landed", "Cancelled"]


def handler(event, _ctx):
    flights = sample_flights()

    # Previous snapshot: latest known status per FlightId.
    prev = {
        item["FlightId"]: item["Status"]
        for item in TABLE.scan(
            ProjectionExpression="FlightId, #S",
            ExpressionAttributeNames={"#S": "Status"},
        )["Items"]
    }

    changed = 0
    with TABLE.batch_writer() as bw:
        for row in flights:
            fid, status = row["FlightId"], row["Status"]
            row["Timestamp"] = datetime.datetime.utcnow().isoformat(timespec="seconds")

            # DynamoDB wants Decimals rather than floats.
            row = json.loads(json.dumps(row), parse_float=Decimal)
            bw.put_item(Item=row)

            if prev.get(fid) and prev[fid] != status:
                changed += 1
                SNS.publish(
                    TopicArn=TOPIC,
                    Subject=f"Flight {fid} status changed to {status}",
                    Message=json.dumps(
                        {"FlightId": fid, "Status": status, "Previous": prev[fid]}
                    ),
                    MessageAttributes={
                        "FlightId": {"DataType": "String", "StringValue": fid}
                    },
                )

    return {"polled": len(flights), "changed": changed}


def sample_flights():
    """Return the current status of the fleet.

    Replace this with a call to a real flight-data API. The return contract is
    a list of dicts, each with at least ``FlightId`` and ``Status``.
    """
    return [
        {
            "FlightId": fid,
            "Status": random.choice(STATUSES),
            "Gate": f"{random.choice('ABCDEF')}{random.randint(1, 30)}",
        }
        for fid in FLEET
    ]
