"""Check event order both before and after completion."""

import json
import unittest

from app.utils.streaming import StreamingContext


def event_type(frame):
    return json.loads(frame.removeprefix("data: "))["type"]


class TestStreaming(unittest.TestCase):
    def test_incremental_progress_and_completion(self):
        stream = StreamingContext()
        stream.emit_progress("indexing", "Indexing paper", 10)
        self.assertEqual([event_type(frame) for frame in stream.drain()], ["progress"])
        stream.emit_progress("synthesis", "Writing summary", 75)
        stream.emit_complete({"summary": "Dental research"})
        self.assertEqual([event_type(frame) for frame in stream.drain()], ["progress", "complete"])

    def test_queued_progress_is_preserved_before_error(self):
        stream = StreamingContext()
        stream.emit_progress("validation", "Checking paper", 5)
        stream.emit_error("Paper not found")
        self.assertEqual([event_type(frame) for frame in stream.generator()], ["progress", "error"])
