#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import contextlib
import mimetypes
from pathlib import Path
from typing import Set

from aiohttp import web
from watchfiles import awatch


ROOT = Path("/home/p/PenelopeGame")
WEB_ROOT = ROOT / "threejs"
WATCH_ROOTS = [WEB_ROOT, ROOT / "tools"]
NO_CACHE_HEADERS = {
    "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
    "Pragma": "no-cache",
    "Expires": "0",
}


class LiveState:
    def __init__(self) -> None:
        self.version = 1
        self.clients: Set[asyncio.Queue[str]] = set()

    async def broadcast(self, message: str) -> None:
        dead = []
        for q in self.clients:
            try:
                q.put_nowait(message)
            except asyncio.QueueFull:
                dead.append(q)
        for q in dead:
            self.clients.discard(q)


STATE = LiveState()


def should_watch(path: Path) -> bool:
    if path.name.startswith("."):
        return False
    if any(part in {"node_modules", "__pycache__", ".git"} for part in path.parts):
        return False
    return path.suffix.lower() in {
        ".html",
        ".js",
        ".json",
        ".css",
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".glb",
        ".gltf",
        ".py",
        ".md",
    }


LIVE_SNIPPET = """
<script>
(function(){
  const params = new URLSearchParams(location.search);
  if(params.get('dev') !== '1') return;
  const badge = document.createElement('div');
  badge.id = '__live_dev_badge';
  badge.style.cssText = 'position:fixed;top:56px;left:50%;transform:translateX(-50%);z-index:99999;' +
    'background:rgba(10,14,22,.88);color:#d9e3ff;border:1px solid rgba(160,180,255,.45);' +
    'border-radius:999px;padding:6px 12px;font:700 11px Nunito,system-ui,sans-serif;' +
    'letter-spacing:.04em;pointer-events:none;backdrop-filter:blur(6px)';
  badge.textContent = 'LIVE DEV';
  document.addEventListener('DOMContentLoaded',()=>document.body.appendChild(badge),{once:true});
  let currentVersion = null;
  const es = new EventSource('/__live_reload');
  es.onmessage = (ev) => {
    const next = String(ev.data || '');
    if(!currentVersion){ currentVersion = next; return; }
    if(next !== currentVersion){
      badge.textContent = 'LIVE DEV · reloading';
      location.reload();
    }
  };
  es.onerror = () => { badge.textContent = 'LIVE DEV · reconnecting'; };
})();
</script>
"""


async def watch_task() -> None:
    def _safe_rel(path: Path) -> str:
        try:
            return str(path.resolve().relative_to(ROOT))
        except Exception:
            return str(path)

    # Keep watcher alive across filesystem/editor edge cases.
    while True:
        try:
            async for changes in awatch(*WATCH_ROOTS):
                changed = []
                for _change, raw_path in changes:
                    path = Path(raw_path)
                    if should_watch(path):
                        changed.append(path)
                if not changed:
                    continue
                STATE.version += 1
                rel = ", ".join(_safe_rel(p) for p in changed[:4])
                print(f"[live] v{STATE.version} {rel}")
                await STATE.broadcast(str(STATE.version))
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            print(f"[live] watcher error: {exc}")
            await asyncio.sleep(0.5)


async def live_reload(request: web.Request) -> web.StreamResponse:
    resp = web.StreamResponse(
        status=200,
        reason="OK",
        headers={
            "Content-Type": "text/event-stream",
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
        },
    )
    await resp.prepare(request)
    q: asyncio.Queue[str] = asyncio.Queue(maxsize=4)
    STATE.clients.add(q)
    try:
        await resp.write(f"data: {STATE.version}\n\n".encode("utf-8"))
        while True:
            msg = await q.get()
            await resp.write(f"data: {msg}\n\n".encode("utf-8"))
    except (asyncio.CancelledError, ConnectionResetError, BrokenPipeError):
        pass
    finally:
        STATE.clients.discard(q)
    return resp


def resolve_path(rel_url: str) -> Path:
    rel = rel_url.lstrip("/") or "index.html"
    path = (WEB_ROOT / rel).resolve()
    if WEB_ROOT not in path.parents and path != WEB_ROOT:
        raise web.HTTPForbidden(text="Forbidden")
    return path


async def static_handler(request: web.Request) -> web.StreamResponse:
    path = resolve_path(request.match_info.get("tail", ""))
    if path.is_dir():
        path = path / "index.html"
    if not path.exists():
        raise web.HTTPNotFound(text="Not Found")
    if path.suffix.lower() == ".html":
        html = path.read_text(encoding="utf-8")
        if LIVE_SNIPPET not in html:
            html = html.replace("</head>", f"{LIVE_SNIPPET}\n</head>")
        return web.Response(text=html, content_type="text/html", headers=NO_CACHE_HEADERS)
    mime, _ = mimetypes.guess_type(str(path))
    return web.FileResponse(path, headers={**NO_CACHE_HEADERS, **({"Content-Type": mime} if mime else {})})


async def on_startup(app: web.Application) -> None:
    app["watcher"] = asyncio.create_task(watch_task())


async def on_cleanup(app: web.Application) -> None:
    task = app.get("watcher")
    if task:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task


def make_app() -> web.Application:
    app = web.Application()
    app.router.add_get("/__live_reload", live_reload)
    app.router.add_get("/{tail:.*}", static_handler)
    app.on_startup.append(on_startup)
    app.on_cleanup.append(on_cleanup)
    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Live-reload dev server for PenelopeGame")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8010)
    args = parser.parse_args()
    print(f"[live] serving {WEB_ROOT} at http://{args.host}:{args.port}/index.html?dev=1")
    web.run_app(make_app(), host=args.host, port=args.port, print=None)
