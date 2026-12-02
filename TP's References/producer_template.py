"""
Kafka producer template — copy this file and fill in make_events().

Run it (from a JupyterLab terminal):
    python producer_template.py --topic my-topic --rate 5
From your laptop (outside Docker, after `pip install confluent-kafka`):
    python producer_template.py --bootstrap localhost:9094 --topic my-topic
Stop it with Ctrl-C.
"""
import argparse
import json
import os
import random
import time
from datetime import datetime, timedelta, timezone

from confluent_kafka import Producer


def now_iso(shift_seconds=0.0):
    """Current UTC time in ISO-8601 (e.g. 2026-11-17T10:00:00.123Z), optionally shifted in the past."""
    t = datetime.now(timezone.utc) - timedelta(seconds=shift_seconds)
    return t.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def make_events():
    """TODO: yield your events, one dict per message.

    Examples: read a CSV row by row, call an API, simulate measurements...
    Include an event-time field so that Spark can use windows and watermarks.
    """
    while True:
        yield {
            "id": random.randint(1, 10),
            "value": round(random.random() * 100, 2),
            "event_time": now_iso(),
        }


def delivery_report(err, msg):
    if err is not None:
        print(f"delivery failed for key={msg.key()}: {err}")


def main():
    ap = argparse.ArgumentParser(description="Send JSON events to a Kafka topic")
    ap.add_argument("--bootstrap", default=os.getenv("KAFKA_BOOTSTRAP", "kafka:9092"))
    ap.add_argument("--topic", required=True)
    ap.add_argument("--rate", type=float, default=2.0, help="messages per second")
    ap.add_argument("--key-field", default=None, help="event field used as message key (optional)")
    ap.add_argument("--limit", type=int, default=0, help="stop after N messages (0 = never)")
    args = ap.parse_args()

    producer = Producer({"bootstrap.servers": args.bootstrap, "client.id": "student-producer"})
    print(f"producing to '{args.topic}' on {args.bootstrap} — Ctrl-C to stop")

    sent = 0
    try:
        for event in make_events():
            key = str(event[args.key_field]) if args.key_field else None
            while True:
                try:
                    producer.produce(args.topic, key=key, value=json.dumps(event),
                                     callback=delivery_report)
                    break
                except BufferError:          # local buffer full: wait for deliveries
                    producer.poll(1)
            producer.poll(0)                 # serve delivery callbacks
            sent += 1
            if sent % 50 == 0:
                print(f"{sent} messages sent")
            if args.limit and sent >= args.limit:
                break
            time.sleep(1.0 / args.rate)
    except KeyboardInterrupt:
        pass
    finally:
        producer.flush(10)                   # never forget: send what is still buffered
        print(f"done: {sent} messages sent")


if __name__ == "__main__":
    main()
