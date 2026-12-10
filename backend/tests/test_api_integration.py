"""Live integration check. Run as a script against an isolated Intellico instance."""

import argparse
import base64
import json
from pathlib import Path
import time

import requests


def read_analysis(response):
    response.raise_for_status()
    content_type = response.headers.get("content-type", "")
    if "text/event-stream" not in content_type:
        return response.json() if "application/json" in content_type else response.content

    for line in response.iter_lines(chunk_size=1):
        if not line.startswith(b"data:"):
            continue
        event = json.loads(line[5:])
        if event["type"] == "error":
            raise RuntimeError(event["error"])
        if event["type"] == "complete":
            return event["data"]
        if event["type"] == "progress":
            print(event["stage"], event["progress"], flush=True)
    raise RuntimeError("Analysis stream closed before completion.")


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def check(session, base_url, pdf, timeout):
    health = session.get(f"{base_url}/health", timeout=10)
    health.raise_for_status()
    require(health.json()["model"]["loaded"], "Model did not initialize.")
    print("PASS health and model initialization", flush=True)
    if not pdf:
        return

    with pdf.open("rb") as upload:
        response = session.post(
            f"{base_url}/api/upload",
            files={"file": (pdf.name, upload, "application/pdf")},
            timeout=60,
        )
    require(response.status_code == 202, f"Upload returned {response.status_code}: {response.text}")
    paper_id = response.json()["paper_id"]
    print("PASS PDF accepted", flush=True)

    deadline = time.monotonic() + timeout
    while True:
        status = session.get(f"{base_url}/api/status/{paper_id}", timeout=15)
        status.raise_for_status()
        if status.json()["status"] == "ready":
            break
        require(time.monotonic() < deadline, "Indexing timed out.")
        time.sleep(2)
    details = session.get(f"{base_url}/api/paper/{paper_id}", timeout=15)
    details.raise_for_status()
    require(details.json()["metadata_extracted"], "Metadata extraction did not finish.")
    print("PASS indexing and metadata persistence", flush=True)

    question = {"question": "What are the main dental findings of this study?"}
    qa_url = f"{base_url}/api/qa/{paper_id}"
    answer = session.post(qa_url, json=question, timeout=timeout)
    answer.raise_for_status()
    require(answer.json().get("num_chunks_used", 0) > 0 and answer.json().get("answer"), "No grounded answer.")
    cached_answer = session.post(qa_url, json=question, timeout=15)
    cached_answer.raise_for_status()
    require(cached_answer.json().get("cache_hit"), "Second question did not hit the cache.")
    print("PASS retrieved answer and cached repeat", flush=True)

    summary_url = f"{base_url}/api/summarize/{paper_id}"
    with session.get(summary_url, stream=True, timeout=timeout) as response:
        require("text/event-stream" in response.headers.get("content-type", ""), "Expected summary stream.")
        summary = read_analysis(response)
    require(summary.get("summary") and "section_summaries" in summary, "Incomplete summary.")
    cached_summary = session.get(summary_url, timeout=15)
    cached_summary.raise_for_status()
    require(cached_summary.json()["metadata"]["cache_hit"], "Expected cached summary.")
    print("PASS streamed and cached summary", flush=True)

    chart_url = f"{base_url}/api/flowchart/{paper_id}"
    with session.get(chart_url, stream=True, timeout=timeout) as response:
        require("text/event-stream" in response.headers.get("content-type", ""), "Expected flowchart stream.")
        chart = read_analysis(response)
    svg = base64.b64decode(chart["svg"], validate=True)
    cached_chart = session.get(chart_url, timeout=15)
    cached_chart.raise_for_status()
    require(b"<svg" in svg and svg == cached_chart.content, "SVG missing or cached bytes differ.")
    print("PASS streamed and cached SVG", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:2750")
    parser.add_argument("--pdf", type=Path)
    parser.add_argument("--timeout", type=int, default=900)
    args = parser.parse_args()
    with requests.Session() as session:
        check(session, args.base_url.rstrip("/"), args.pdf, args.timeout)


if __name__ == "__main__":
    main()
