#!/usr/bin/env python3
r"""
folder_browser.py  v1.0.0
Lightweight folder browser -- 1st-level folder view with sub-folder preview.
Default root: C:/Users/sandeep/Downloads
Run:  python folder_browser.py
Opens http://localhost:8766 in your browser automatically.
"""

import os, sys, json, subprocess, threading, webbrowser
from pathlib import Path
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, unquote

SCRIPT_NAME  = "folder_browser.py"
VERSION      = "1.1.0"
PORT         = 8766
DEFAULT_PATH = r"C:\Users\sandeep\Downloads"

# ---------------------------------------------------------------------------
# HTML UI
# ---------------------------------------------------------------------------
HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Folder Browser</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Segoe UI',system-ui,sans-serif;background:#f0f2f7;color:#1e293b;
     display:flex;flex-direction:column;height:100vh;overflow:hidden}
.topbar{background:#1a1a2e;color:#fff;padding:9px 16px;
        display:flex;align-items:center;gap:10px;flex-shrink:0}
.topbar h1{font-size:14px;font-weight:700;letter-spacing:.3px;white-space:nowrap}
#pathInput{flex:1;padding:6px 11px;border-radius:6px;border:none;font-size:13px;
           background:#2d2d44;color:#e2e8f0;outline:none;min-width:0}
#pathInput:focus{background:#393960}
.go-btn{padding:6px 16px;background:#4f8ef7;color:#fff;border:none;border-radius:6px;
        cursor:pointer;font-size:13px;font-weight:600;white-space:nowrap;flex-shrink:0}
.go-btn:hover{background:#3a7ae0}
.breadcrumb{background:#fff;border-bottom:1px solid #e2e8f0;padding:6px 16px;
            font-size:12px;display:flex;align-items:center;gap:3px;
            flex-shrink:0;flex-wrap:wrap;min-height:32px}
.up-btn{background:#f1f5f9;border:1px solid #e2e8f0;border-radius:5px;
        padding:3px 10px;font-size:11px;color:#475569;cursor:pointer;margin-right:6px}
.up-btn:hover{background:#e2e8f0}
.up-btn:disabled{opacity:.4;cursor:default}
.bc-sep{color:#cbd5e1;padding:0 1px}
.bc-part{color:#4f8ef7;cursor:pointer;font-weight:500}
.bc-part:hover{text-decoration:underline}
.bc-cur{color:#374151;font-weight:700}
.content{flex:1;overflow-y:auto;padding:12px 16px;display:flex;flex-direction:column;gap:5px}
.frow{background:#fff;border:1px solid #e5e7eb;border-radius:9px;
      padding:9px 13px;display:flex;align-items:center;
      transition:box-shadow .15s,border-color .15s}
.frow:hover{box-shadow:0 2px 10px rgba(0,0,0,.09);border-color:#c7d2fe}
.f-icon{font-size:19px;margin-right:10px;flex-shrink:0;line-height:1}
.f-name{font-size:14px;font-weight:700;color:#1e293b;flex-shrink:0;
        max-width:260px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.f-actions{display:flex;gap:6px;margin-left:12px;flex-shrink:0}
.fbtn{display:flex;align-items:center;gap:4px;padding:5px 11px;border:none;
      border-radius:6px;cursor:pointer;font-size:12px;font-weight:600;
      white-space:nowrap;transition:background .12s}
.fbtn-nav{background:#eff6ff;color:#2563eb}
.fbtn-nav:hover{background:#dbeafe}
.fbtn-exp{background:#f0fdf4;color:#15803d}
.fbtn-exp:hover{background:#dcfce7}
.f-subs{flex:1;display:flex;align-items:center;gap:5px;
        margin-left:12px;overflow:hidden;min-width:0}
.sub-chip{font-size:10px;color:#64748b;background:#f8fafc;border:1px solid #e2e8f0;
          border-radius:4px;padding:2px 7px;white-space:nowrap;flex-shrink:0}
.sub-more{font-size:10px;color:#94a3b8;white-space:nowrap;flex-shrink:0;margin-left:2px}
.empty{padding:40px;text-align:center;color:#94a3b8;font-size:14px}
.err-msg{color:#ef4444}
.statusbar{background:#fff;border-top:1px solid #e5e7eb;padding:4px 16px;
           font-size:11px;color:#94a3b8;flex-shrink:0}
.filterbar{background:#f8fafc;border-bottom:1px solid #e2e8f0;padding:6px 16px;
           display:flex;align-items:center;gap:8px;flex-shrink:0}
.filterbar label{font-size:12px;color:#64748b;white-space:nowrap;font-weight:500}
#filterInput{flex:1;max-width:320px;padding:5px 10px;border:1px solid #e2e8f0;
             border-radius:6px;font-size:13px;outline:none;background:#fff;color:#1e293b}
#filterInput:focus{border-color:#4f8ef7;box-shadow:0 0 0 2px rgba(79,142,247,.15)}
#filterInput.active{border-color:#f59e0b;background:#fffbeb}
.clear-btn{padding:4px 10px;background:none;border:1px solid #e2e8f0;border-radius:5px;
           font-size:11px;color:#94a3b8;cursor:pointer}
.clear-btn:hover{background:#f1f5f9;color:#475569}
#filterCount{font-size:11px;color:#94a3b8;white-space:nowrap}
.f-name mark{background:#fef08a;color:#1e293b;border-radius:2px;font-weight:700}
</style>
</head>
<body>

<div class="topbar">
  <h1>&#128194; Folder Browser</h1>
  <input id="pathInput" placeholder="Type a folder path and press Enter..."
         onkeydown="if(event.key==='Enter')go()"/>
  <button class="go-btn" onclick="go()">Go</button>
</div>

<div class="breadcrumb" id="breadcrumb"></div>

<div class="filterbar">
  <label>&#128269; Filter:</label>
  <input id="filterInput" placeholder="e.g. AWS &nbsp;&rarr;&nbsp; matches AWS, 1AWS2, MyAWS ..."
         oninput="applyFilter()" onkeydown="if(event.key==='Escape')clearFilter()"/>
  <button class="clear-btn" onclick="clearFilter()">&#10005; Clear</button>
  <span id="filterCount"></span>
</div>

<div class="content"   id="content"><div class="empty">Loading...</div></div>
<div class="statusbar" id="status"></div>

<script>
let curPath = '';
let allFolders = [];   // full unfiltered list for the current path

async function loadPath(path) {
  document.getElementById('content').innerHTML = '<div class="empty">Loading...</div>';
  try {
    const r = await fetch('/api/list?path=' + encodeURIComponent(path));
    const d = await r.json();
    if (d.error) { return showErr(d.error); }
    curPath = d.path;
    allFolders = d.folders || [];
    document.getElementById('pathInput').value = curPath;
    renderBreadcrumb(d.parts, d.parent);
    applyFilter();   // renders with any active filter
  } catch(e) { showErr(String(e)); }
}

// Convert user input to a regex: "AWS" -> /aws/i (implicit %...%)
function buildPattern(raw) {
  const term = raw.trim();
  if (!term) return null;
  // Escape regex special chars, then treat * as .* for explicit wildcards
  const escaped = term.replace(/[.+^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*');
  return new RegExp(escaped, 'i');
}

function applyFilter() {
  const raw = document.getElementById('filterInput').value;
  const pat = buildPattern(raw);
  const fi  = document.getElementById('filterInput');
  fi.classList.toggle('active', !!pat);

  const visible = pat ? allFolders.filter(f => pat.test(f.name)) : allFolders;

  renderFolders(visible, pat);

  const total = allFolders.length;
  const shown = visible.length;
  const fc = document.getElementById('filterCount');
  if (pat) {
    fc.textContent = shown + ' of ' + total + ' match';
  } else {
    fc.textContent = '';
  }
  document.getElementById('status').textContent =
    shown + ' folder' + (shown !== 1 ? 's' : '') + '   ' + curPath;
}

function clearFilter() {
  document.getElementById('filterInput').value = '';
  applyFilter();
  document.getElementById('filterInput').focus();
}

function go() {
  const v = document.getElementById('pathInput').value.trim();
  if (v) { document.getElementById('filterInput').value = ''; loadPath(v); }
}

function renderBreadcrumb(parts, parent) {
  const el = document.getElementById('breadcrumb');
  el.innerHTML = '';
  const up = document.createElement('button');
  up.className = 'up-btn'; up.textContent = '\u2191 Up';
  up.disabled = !parent;
  up.onclick = () => { if (parent) loadPath(parent); };
  el.appendChild(up);
  (parts || []).forEach((pt, i) => {
    if (i > 0) {
      const s = document.createElement('span');
      s.className = 'bc-sep'; s.textContent = '\u203a'; el.appendChild(s);
    }
    const sp = document.createElement('span');
    sp.textContent = pt.label;
    sp.className = (i < parts.length - 1) ? 'bc-part' : 'bc-cur';
    if (i < parts.length - 1) sp.onclick = () => loadPath(pt.path);
    el.appendChild(sp);
  });
}

function highlight(text, pat) {
  if (!pat) return document.createTextNode(text);
  const span = document.createElement('span');
  let last = 0, m;
  pat.lastIndex = 0;
  const re = new RegExp(pat.source, 'gi');
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) span.appendChild(document.createTextNode(text.slice(last, m.index)));
    const mark = document.createElement('mark');
    mark.textContent = m[0];
    span.appendChild(mark);
    last = re.lastIndex;
    if (m[0].length === 0) { re.lastIndex++; }
  }
  if (last < text.length) span.appendChild(document.createTextNode(text.slice(last)));
  return span;
}

function renderFolders(folders, pat) {
  const el = document.getElementById('content');
  if (!folders || !folders.length) {
    const msg = pat ? 'No folders match \u201c' + document.getElementById('filterInput').value + '\u201d'
                    : 'No sub-folders found here.';
    el.innerHTML = '<div class="empty">' + msg + '</div>'; return;
  }
  el.innerHTML = '';
  folders.forEach(f => {
    const row = document.createElement('div');
    row.className = 'frow';

    const ic = document.createElement('span');
    ic.className = 'f-icon'; ic.textContent = '\uD83D\uDCC1'; row.appendChild(ic);

    const nm = document.createElement('span');
    nm.className = 'f-name'; nm.title = f.path;
    nm.appendChild(highlight(f.name, pat));
    row.appendChild(nm);

    const acts = document.createElement('div');
    acts.className = 'f-actions';

    const bNav = document.createElement('button');
    bNav.className = 'fbtn fbtn-nav';
    bNav.textContent = '\u25B6 Open';
    bNav.title = 'Browse into this folder';
    bNav.onclick = () => loadPath(f.path);
    acts.appendChild(bNav);

    const bExp = document.createElement('button');
    bExp.className = 'fbtn fbtn-exp';
    bExp.textContent = '\uD83D\uDDC2 Explorer';
    bExp.title = 'Open in Windows Explorer';
    bExp.onclick = () => openExplorer(f.path);
    acts.appendChild(bExp);

    row.appendChild(acts);

    if (f.subfolders && f.subfolders.length) {
      const subs = document.createElement('div');
      subs.className = 'f-subs';
      const shown = f.subfolders.slice(0, 12);
      const rest  = f.subfolders.length - shown.length;
      shown.forEach(s => {
        const chip = document.createElement('span');
        chip.className = 'sub-chip'; chip.textContent = s; subs.appendChild(chip);
      });
      if (rest > 0) {
        const m = document.createElement('span');
        m.className = 'sub-more'; m.textContent = '+' + rest + ' more'; subs.appendChild(m);
      }
      row.appendChild(subs);
    }
    el.appendChild(row);
  });
}

async function openExplorer(path) {
  try {
    const r = await fetch('/api/explore', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({path: path})
    });
    const d = await r.json();
    if (d.error) alert('Could not open Explorer: ' + d.error);
  } catch(e) { alert('Error: ' + e); }
}

function showErr(msg) {
  document.getElementById('content').innerHTML =
    '<div class="empty err-msg">' + msg + '</div>';
  document.getElementById('status').textContent = 'Error';
}

window.onload = () => {
  fetch('/api/default').then(r => r.json()).then(d => loadPath(d.path))
    .catch(e => showErr(String(e)));
};
</script>
</body>
</html>"""


# ---------------------------------------------------------------------------
# HTTP Handler
# ---------------------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    default_path = DEFAULT_PATH

    def log_message(self, fmt, *args): pass

    def _send(self, code, body, ct="application/json"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ct)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json(self, obj):
        self._send(200, json.dumps(obj, ensure_ascii=False))

    def _err(self, msg, code=400):
        self._send(code, json.dumps({"error": msg}))

    def _body(self):
        n = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(n)) if n else {}

    def do_GET(self):
        parsed = urlparse(self.path)
        p  = parsed.path
        qs = parse_qs(parsed.query)

        if p == "/":
            self._send(200, HTML.encode("utf-8"), "text/html; charset=utf-8")
        elif p == "/api/default":
            self._json({"path": self.default_path})
        elif p == "/api/list":
            raw = unquote(qs.get("path", [""])[0]).strip() or self.default_path
            self._list(raw)
        else:
            self._err("Not found", 404)

    def do_POST(self):
        if urlparse(self.path).path != "/api/explore":
            return self._err("Not found", 404)
        body = self._body()
        path = body.get("path", "").strip()
        if not path or not os.path.isdir(path):
            return self._err("Invalid or missing directory path")
        try:
            if os.name == "nt":
                subprocess.Popen(["explorer", path])
            else:
                subprocess.Popen(["xdg-open", path])
            self._json({"ok": True})
        except Exception as exc:
            self._err(str(exc))

    def _list(self, raw: str):
        try:
            path = Path(raw).resolve()
        except Exception as exc:
            return self._err(str(exc))
        if not path.exists():
            return self._err("Path not found: " + raw)
        if not path.is_dir():
            return self._err("Not a directory: " + raw)

        parts  = self._parts(path)
        parent = str(path.parent) if path.parent != path else None

        folders = []
        try:
            for e in sorted(path.iterdir(), key=lambda x: x.name.lower()):
                if not e.is_dir() or e.is_symlink():
                    continue
                subs = []
                try:
                    for s in sorted(e.iterdir(), key=lambda x: x.name.lower()):
                        if s.is_dir() and not s.is_symlink():
                            subs.append(s.name)
                except PermissionError:
                    pass
                folders.append({"name": e.name, "path": str(e), "subfolders": subs})
        except PermissionError:
            return self._err("Permission denied: " + raw)

        self._json({"path": str(path), "parent": parent,
                    "parts": parts, "folders": folders})

    @staticmethod
    def _parts(path: Path):
        crumbs = []
        cur = path
        while True:
            crumbs.append(cur)
            p = cur.parent
            if p == cur:
                break
            cur = p
        crumbs.reverse()
        return [{"label": c.name or str(c), "path": str(c)} for c in crumbs]


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def find_free_port(start: int) -> int:
    import socket
    for port in range(start, start + 20):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(("127.0.0.1", port)); return port
        except OSError:
            continue
    return start


def main():
    os.system("cls" if os.name == "nt" else "clear")
    start_time = datetime.now()
    script_dir = Path(__file__).parent
    output_dir = script_dir / "logs_and_reports"
    output_dir.mkdir(exist_ok=True)

    ts       = start_time.strftime("%Y%m%d_%H%M%S")
    log_path = output_dir / f"folder_browser_{ts}.log"
    log_file = open(log_path, "w", encoding="utf-8")

    def log(msg=""):
        print(msg)
        log_file.write(msg + "\n")
        log_file.flush()

    log("=" * 60)
    log(f"  {SCRIPT_NAME}  v{VERSION}")
    log(f"  Started: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    log("=" * 60)
    log(f"\nDefault root : {DEFAULT_PATH}")

    Handler.default_path = DEFAULT_PATH
    port = find_free_port(PORT)
    url  = f"http://localhost:{port}"

    try:
        server = HTTPServer(("127.0.0.1", port), Handler)
    except OSError as exc:
        log(f"\nERROR: Cannot start server: {exc}")
        log_file.close()
        sys.exit(1)

    log(f"Server       : {url}")
    log("Opening browser... (press Ctrl+C to stop)\n")
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()

    rpt = output_dir / f"folder_browser_report_{ts}.txt"
    with open(rpt, "w", encoding="utf-8") as f:
        f.write("=" * 60 + "\n")
        f.write(f"  SCRIPT REPORT: {SCRIPT_NAME}  v{VERSION}\n")
        f.write("=" * 60 + "\n")
        f.write(f"  Start Time   : {start_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"  Server URL   : {url}\n")
        f.write(f"  Default root : {DEFAULT_PATH}\n")
        f.write("=" * 60 + "\n")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log("\nServer stopped.")
    finally:
        end_time = datetime.now()
        dur = round((end_time - start_time).total_seconds(), 1)
        with open(rpt, "a", encoding="utf-8") as f:
            f.write(f"  End Time     : {end_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"  Duration     : {dur}s\n")
            f.write(f"  Outcome      : SUCCESS\n")
            f.write("=" * 60 + "\n")
        log_file.close()
        sys.exit(0)


if __name__ == "__main__":
    main()
