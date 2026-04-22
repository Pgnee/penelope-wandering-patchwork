#!/usr/bin/env python3
"""
Run exported ComfyUI API workflows with lightweight prompt/model/seed overrides.

This is the repo's generic production runner for local 5090 asset waves.
It assumes ComfyUI is running locally and that the workflow was exported from
ComfyUI using "Save (API format)".

Example:
  python3 tools/comfy_workflow_runner.py \
    --workflow docs/comfyui/bg_room_day.json \
    --set 6.inputs.text="storybook princess bedroom, warm window light" \
    --set 7.inputs.text="low quality, watermark, text" \
    --prefix room_shell_wave01 \
    --download assets_source/comfy_runs/room_shell_wave01.png
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Any


DEFAULT_SERVER = "http://127.0.0.1:8188"
ROOT = Path("/home/p/PenelopeGame")


def parse_value(raw: str) -> Any:
    lowered = raw.lower()
    if lowered == "true":
        return True
    if lowered == "false":
        return False
    if lowered == "null":
        return None
    try:
        if raw.startswith(("0", "-0")) and raw not in {"0", "0.0"} and not raw.startswith("0."):
            raise ValueError
        return int(raw)
    except ValueError:
        pass
    try:
        return float(raw)
    except ValueError:
        pass
    if raw.startswith("{") or raw.startswith("["):
        return json.loads(raw)
    return raw


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def save_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
        fh.write("\n")


def set_dotted(payload: dict[str, Any], dotted: str, value: Any) -> None:
    node: Any = payload
    parts = dotted.split(".")
    for key in parts[:-1]:
        if key not in node or not isinstance(node[key], dict):
            node[key] = {}
        node = node[key]
    node[parts[-1]] = value


def auto_set_prefix(payload: dict[str, Any], prefix: str) -> bool:
    updated = False
    for node in payload.values():
        if not isinstance(node, dict):
            continue
        if node.get("class_type") == "SaveImage":
            node.setdefault("inputs", {})["filename_prefix"] = prefix
            updated = True
    return updated


def request_json(url: str, method: str = "GET", payload: dict[str, Any] | None = None) -> Any:
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


def queue_workflow(server: str, workflow: dict[str, Any]) -> str:
    body = {"prompt": workflow, "client_id": f"penelope-{uuid.uuid4().hex[:10]}"}
    result = request_json(f"{server}/prompt", method="POST", payload=body)
    if "prompt_id" not in result:
      raise RuntimeError(f"ComfyUI rejected workflow: {json.dumps(result, indent=2)}")
    return str(result["prompt_id"])


def wait_for_history(server: str, prompt_id: str, timeout: float) -> dict[str, Any]:
    started = time.time()
    while True:
        history = request_json(f"{server}/history/{prompt_id}")
        if prompt_id in history:
            return history[prompt_id]
        if time.time() - started > timeout:
            raise TimeoutError(f"Timed out waiting for ComfyUI prompt {prompt_id}")
        time.sleep(1.5)


def download_first_image(server: str, history: dict[str, Any], dest: Path) -> Path:
    outputs = history.get("outputs", {})
    for node_output in outputs.values():
        for image in node_output.get("images", []):
            query = urllib.parse.urlencode({
                "filename": image["filename"],
                "subfolder": image.get("subfolder", ""),
                "type": image.get("type", "output"),
            })
            with urllib.request.urlopen(f"{server}/view?{query}", timeout=120) as resp:
                data = resp.read()
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            return dest
    raise RuntimeError("Workflow finished, but no saved image was found in /history outputs")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a local ComfyUI API workflow with overrides")
    parser.add_argument("--workflow", required=True, help="Path to exported API workflow JSON")
    parser.add_argument("--server", default=DEFAULT_SERVER, help="ComfyUI base URL")
    parser.add_argument("--set", action="append", default=[], help='Override in dotted form, e.g. 6.inputs.text="prompt"')
    parser.add_argument("--prefix", help="Apply filename_prefix to all SaveImage nodes")
    parser.add_argument("--save-effective", help="Write the effective workflow JSON after overrides")
    parser.add_argument("--download", help="Download the first saved image to this path")
    parser.add_argument("--timeout", type=float, default=1800.0, help="Seconds to wait for completion")
    parser.add_argument("--dry-run", action="store_true", help="Print effective workflow and exit")
    args = parser.parse_args()

    workflow_path = (ROOT / args.workflow).resolve() if not os.path.isabs(args.workflow) else Path(args.workflow)
    workflow = load_json(workflow_path)

    for override in args.set:
        if "=" not in override:
            raise SystemExit(f"Invalid --set override: {override}")
        dotted, raw_value = override.split("=", 1)
        set_dotted(workflow, dotted, parse_value(raw_value))

    if args.prefix:
        auto_set_prefix(workflow, args.prefix)

    if args.save_effective:
        save_json(Path(args.save_effective), workflow)

    if args.dry_run:
        json.dump(workflow, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return

    prompt_id = queue_workflow(args.server, workflow)
    print(f"Queued prompt_id={prompt_id}")
    history = wait_for_history(args.server, prompt_id, args.timeout)
    status = history.get("status", {})
    print(json.dumps(status, indent=2))

    if args.download:
        saved = download_first_image(args.server, history, Path(args.download))
        print(f"Downloaded first image to {saved}")


if __name__ == "__main__":
    main()
