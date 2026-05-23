#!/usr/bin/env python3
"""
disk_scanner.py v1.1.0
Disk Space Analyzer — scans any folder, saves to SQLite, generates
an interactive HTML report. No third-party packages required.

Usage:
  python disk_scanner.py
  (Starts a local web server and opens browser for exploration)
"""

import os
import sys
import json
import sqlite3
import shutil
import traceback
import webbrowser
from pathlib import Path
from datetime import datetime
import http.server
import socketserver
import urllib.parse
import threading
import logging

SCRIPT_NAME = "disk_scanner.py"
VERSION     = "1.1.0"
DB_NAME     = "disk_analyzer.db"

# ─────────────────────────────────────────────────────────────────────────────
# EMBEDDED HTML TEMPLATE
# ─────────────────────────────────────────────────────────────────────────────
HTML_TEMPLATE = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Disk Analyzer Report</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Segoe UI',Tahoma,sans-serif;background:#f0f2f5;color:#1a1a2e;
     height:100vh;display:flex;flex-direction:column;overflow:hidden}

/* ── TOP BAR ── */
.topbar{background:#1a1a2e;color:white;padding:9px 14px;display:flex;
        align-items:center;gap:10px;flex-shrink:0;flex-wrap:wrap}
.topbar h1{font-size:15px;font-weight:700;white-space:nowrap}
.topbar .scan-path{font-size:11px;color:#7fb3ff;flex:1;overflow:hidden;
                   text-overflow:ellipsis;white-space:nowrap}
.topbar .scan-meta{font-size:10px;color:#888;white-space:nowrap}
.topbar select{background:#2d2d4a;border:1px solid #444;color:#ccc;
               border-radius:4px;padding:3px 7px;font-size:11px;cursor:pointer}
.btn{padding:5px 11px;border:none;border-radius:5px;cursor:pointer;
     font-size:12px;font-weight:600;white-space:nowrap}
.btn-primary{background:#2563eb;color:white}
.btn-primary:hover{background:#1d4ed8}

/* ── FILTER BAR ── */
.filterbar{background:white;border-bottom:1px solid #e0e0e0;padding:6px 14px;
           display:flex;align-items:center;gap:9px;flex-shrink:0;flex-wrap:wrap}
.filterbar label{font-size:11px;color:#666;font-weight:600;white-space:nowrap}
.filterbar input,.filterbar select{border:1px solid #ccc;border-radius:4px;
                                    padding:3px 7px;font-size:12px}
.filterbar input[type=text]{width:140px}
.fsep{width:1px;height:16px;background:#ddd;flex-shrink:0}

/* ── BREADCRUMB ── */
.breadcrumb{background:#f7f8fc;border-bottom:1px solid #e8e8e8;padding:5px 14px;
            font-size:12px;display:flex;align-items:center;gap:4px;
            flex-shrink:0;flex-wrap:wrap;min-height:28px}
.bc-item{color:#4f8ef7;cursor:pointer;padding:1px 4px;border-radius:3px}
.bc-item:hover{background:#e8f0fe}
.bc-sep{color:#bbb}
.bc-cur{font-weight:700;color:#1a1a2e}

/* ── MAIN SPLIT ── */
.main{display:flex;flex:1;overflow:hidden}

/* ── TREE PANEL ── */
.tree-panel{width:360px;min-width:180px;max-width:600px;background:white;
            border-right:2px solid #e8e8e8;display:flex;flex-direction:column;
            overflow:hidden;flex-shrink:0}
.panel-hdr{padding:7px 11px;background:#f7f8fc;border-bottom:1px solid #eee;
           font-size:10px;font-weight:700;color:#999;text-transform:uppercase;
           letter-spacing:1px;display:flex;justify-content:space-between}
.panel-hdr .act{cursor:pointer;color:#4f8ef7;text-transform:none;font-weight:600}
.tree-scroll{flex:1;overflow-y:auto;padding:3px 0}

/* tree row */
.ti{display:flex;align-items:center;padding:3px 6px 3px 0;cursor:pointer;
    border-radius:5px;margin:1px 3px;user-select:none}
.ti:hover{background:#f0f4ff}
.ti.active{background:#e8f0fe}
.ti.active .ti-name{color:#2563eb;font-weight:600}
.ti-indent{flex-shrink:0}
.ti-tog{width:14px;text-align:center;font-size:9px;color:#ccc;flex-shrink:0}
.ti-icon{margin-right:4px;font-size:12px;flex-shrink:0}
.ti-name{font-size:12px;flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.ti-size{font-size:11px;font-weight:700;white-space:nowrap;margin-left:5px;flex-shrink:0}
.sz-xl{color:#dc2626}.sz-lg{color:#ea580c}.sz-md{color:#ca8a04}
.sz-sm{color:#16a34a}.sz-xs{color:#94a3b8}

/* ── VIZ PANEL ── */
.viz-panel{flex:1;display:flex;flex-direction:column;overflow:hidden;background:#f7f8fc}
.viz-tabs{display:flex;gap:5px;padding:7px 11px 0}
.vtab{padding:4px 13px;border-radius:6px 6px 0 0;font-size:12px;font-weight:600;
      cursor:pointer;background:#e2e8f0;color:#64748b;border:none;
      border-bottom:2px solid transparent}
.vtab.active{background:white;color:#2563eb;border-bottom:2px solid #2563eb}
.viz-content{flex:1;overflow:hidden;background:white;margin:0 11px;
             border-radius:0 6px 6px 6px;padding:10px;display:flex;
             flex-direction:column;gap:6px}
.viz-hint{font-size:10px;color:#94a3b8;flex-shrink:0}

/* treemap */
#treemap-svg{width:100%;flex:1;display:block;min-height:100px}
.tm-cell{cursor:pointer}
.tm-cell rect{transition:opacity .15s}
.tm-cell:hover rect{opacity:.82}

/* bar chart & files */
.bar-scroll, .files-scroll{flex:1;overflow-y:auto}
.bar-row{display:flex;align-items:center;gap:7px;padding:3px 0;cursor:pointer;border-radius:4px}
.bar-row:hover{background:#f8fafc}
.bar-lbl{font-size:12px;width:170px;overflow:hidden;text-overflow:ellipsis;
         white-space:nowrap;flex-shrink:0}
.bar-wrap{flex:1;background:#f1f5f9;border-radius:3px;height:18px;overflow:hidden}
.bar-fill{height:100%;border-radius:3px;display:flex;align-items:center;padding-left:5px}
.bar-fill span{font-size:10px;color:white;font-weight:600;white-space:nowrap}
.bar-sz{font-size:11px;font-weight:700;width:68px;text-align:right;flex-shrink:0}
.bar-pct{font-size:10px;color:#94a3b8;width:38px;text-align:right;flex-shrink:0}

.file-row{display:flex;align-items:center;gap:7px;padding:4px 6px;border-bottom:1px solid #f1f5f9;}
.file-row:hover{background:#f8fafc}
.file-name{font-size:12px;font-weight:600;flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.file-path{font-size:10px;color:#94a3b8;flex:2;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.file-sz{font-size:11px;font-weight:700;width:80px;text-align:right;flex-shrink:0}

/* ── STATS BAR ── */
.statsbar{background:white;border-top:1px solid #e0e0e0;padding:5px 14px;
          display:flex;gap:18px;align-items:center;flex-shrink:0;flex-wrap:wrap}
.stat{display:flex;flex-direction:column}
.stat-val{font-size:14px;font-weight:800;color:#1a1a2e}
.stat-lbl{font-size:9px;color:#999;text-transform:uppercase;letter-spacing:.6px}
.disk-bw{flex:1;min-width:60px;height:6px;background:#e2e8f0;border-radius:3px;overflow:hidden}
.disk-bf{height:100%;border-radius:3px}

/* ── MODAL ── */
.modal-overlay{position:fixed;top:0;left:0;right:0;bottom:0;background:rgba(0,0,0,0.5);display:none;align-items:center;justify-content:center;z-index:9999}
.modal{background:white;border-radius:8px;width:600px;max-width:90%;display:flex;flex-direction:column;box-shadow:0 10px 25px rgba(0,0,0,0.2)}
.modal-hdr{padding:12px 16px;border-bottom:1px solid #eee;font-weight:700;display:flex;justify-content:space-between}
.modal-cls{cursor:pointer;color:#999;}
.modal-body{padding:16px;height:60vh;overflow-y:auto;}
.modal-ftr{padding:12px 16px;border-top:1px solid #eee;display:flex;justify-content:flex-end;gap:10px}
.explore-ti{display:flex;padding:5px;cursor:pointer;border-radius:4px;font-size:13px}
.explore-ti:hover{background:#f0f4ff}

/* ── TOOLTIP ── */
#tt{position:fixed;background:#1e293b;color:white;border-radius:8px;
    padding:9px 13px;font-size:12px;pointer-events:none;display:none;
    z-index:1000;max-width:230px;box-shadow:0 8px 24px rgba(0,0,0,.3)}
#tt h4{font-size:12px;color:#7fb3ff;margin-bottom:5px;word-break:break-all}
#tt table{border-collapse:collapse;width:100%}
#tt td{padding:2px 0}
#tt td:last-child{text-align:right;font-weight:700}
#tt tr{border-bottom:1px solid #334155}
#tt tr:last-child{border:none}

/* ── RESIZE HANDLE ── */
.rh{width:4px;cursor:col-resize;background:transparent;flex-shrink:0}
.rh:hover{background:#4f8ef7}

/* ── MISC ── */
.hidden{display:none!important}
::-webkit-scrollbar{width:5px}
::-webkit-scrollbar-track{background:#f1f5f9}
::-webkit-scrollbar-thumb{background:#cbd5e1;border-radius:3px}
::-webkit-scrollbar-thumb:hover{background:#94a3b8}

#loader{display:none;font-weight:700;color:#2563eb;font-size:12px;}
</style>
</head>
<body>

<!-- TOP BAR -->
<div class="topbar">
  <h1>🗂 Disk Analyzer</h1>
  <div class="scan-path" id="scanPath">Loading...</div>
  <select id="histSel" title="Switch scan history"></select>
  <div class="scan-meta" id="scanMeta">—</div>
  <button class="btn btn-primary" onclick="openExploreMode()">
    + New Scan
  </button>
  <span id="loader">Scanning...</span>
</div>

<!-- FILTER BAR -->
<div class="filterbar">
  <label>Min size:</label>
  <select id="fSize" onchange="applyFilters()">
    <option value="0">All sizes</option>
    <option value="1048576">≥ 1 MB</option>
    <option value="10485760">≥ 10 MB</option>
    <option value="104857600" selected>≥ 100 MB</option>
    <option value="1073741824">≥ 1 GB</option>
    <option value="10737418240">≥ 10 GB</option>
  </select>
  <div class="fsep"></div>
  <label>Search folder:</label>
  <input type="text" id="fSearch" placeholder="name contains…" oninput="applyFilters()"/>
  <div class="fsep"></div>
  <label>Sort:</label>
  <select id="fSort" onchange="applyFilters()">
    <option value="size">Size ↓</option>
    <option value="name">Name A–Z</option>
    <option value="files">File count ↓</option>
  </select>
  <div class="fsep"></div>
  <label>Tree depth:</label>
  <select id="fDepth" onchange="renderTree()">
    <option value="2">2 levels</option>
    <option value="3" selected>3 levels</option>
    <option value="4">4 levels</option>
    <option value="99">All</option>
  </select>
</div>

<!-- BREADCRUMB -->
<div class="breadcrumb" id="breadcrumb"></div>

<!-- MAIN -->
<div class="main">
  <div class="tree-panel" id="treePanel">
    <div class="panel-hdr">
      <span style="color:#666;cursor:default">Folder Tree</span>
      <span class="act" onclick="collapseAll()">Collapse All</span>
    </div>
    <div class="tree-scroll" id="treeScroll"></div>
  </div>

  <div class="rh" id="rh"></div>

  <div class="viz-panel">
    <div class="viz-tabs">
      <button class="vtab active" id="tab-tm" onclick="switchTab('tm')">Treemap</button>
      <button class="vtab" id="tab-bar" onclick="switchTab('bar')">Bar Chart</button>
      <button class="vtab" id="tab-top" onclick="switchTab('top')">Top Files</button>
    </div>
    <div class="viz-content">
      <!-- TREEMAP PANE -->
      <div id="pane-tm" style="display:flex;flex-direction:column;flex:1;overflow:hidden">
        <div class="viz-hint">Click a block to drill in &nbsp;•&nbsp; Breadcrumb to drill up &nbsp;•&nbsp; Hover for details</div>
        <svg id="treemap-svg"></svg>
      </div>
      <!-- BAR CHART PANE -->
      <div id="pane-bar" class="hidden" style="flex:1;overflow:hidden;display:flex;flex-direction:column">
        <div class="viz-hint">Click a bar to drill in &nbsp;•&nbsp; Hover for details</div>
        <div class="bar-scroll" id="barContent"></div>
      </div>
      <!-- TOP FILES PANE -->
      <div id="pane-top" class="hidden" style="flex:1;overflow:hidden;display:flex;flex-direction:column">
        <div class="viz-hint">10 largest files mapped recursively from within this folder</div>
        <div class="files-scroll" id="filesContent"></div>
      </div>
    </div>
  </div>
</div>

<!-- STATS BAR -->
<div class="statsbar">
  <div class="stat"><span class="stat-val" id="st-name">—</span><span class="stat-lbl">Root Folder</span></div>
  <div class="stat"><span class="stat-val" id="st-size">—</span><span class="stat-lbl">Scanned Size</span></div>
  <div class="stat"><span class="stat-val" id="st-files">—</span><span class="stat-lbl">Files</span></div>
  <div class="stat"><span class="stat-val" id="st-fldrs">—</span><span class="stat-lbl">Folders</span></div>
  <div class="stat"><span class="stat-val" id="st-free">—</span><span class="stat-lbl">Disk Free</span></div>
  <div class="stat"><span class="stat-val" id="st-dtotal">—</span><span class="stat-lbl">Disk Total</span></div>
  <div class="disk-bw"><div class="disk-bf" id="diskFill" style="background:linear-gradient(90deg,#4f8ef7,#e04f4f)"></div></div>
  <div class="stat"><span class="stat-val" id="st-pct">—</span><span class="stat-lbl">Disk Used %</span></div>
  <div class="stat" style="margin-left:auto"><span class="stat-val" id="st-dur">—</span><span class="stat-lbl">Scan Duration</span></div>
</div>

<!-- TOOLTIP -->
<div id="tt">
  <h4 id="tt-name"></h4>
  <table>
    <tr><td>Total size</td><td id="tt-size"></td></tr>
    <tr><td>Own files size</td><td id="tt-own"></td></tr>
    <tr><td>Files</td><td id="tt-files"></td></tr>
    <tr><td>Subfolders</td><td id="tt-fldrs"></td></tr>
    <tr><td>% of current view</td><td id="tt-pct"></td></tr>
  </table>
</div>

<!-- EXPLORE MODAL -->
<div class="modal-overlay" id="exploreModal">
  <div class="modal">
    <div class="modal-hdr">
      <span>Explore File System</span>
      <span class="modal-cls" onclick="document.getElementById('exploreModal').style.display='none'">✕</span>
    </div>
    <div style="padding: 10px 16px; background: #fdfdfd; border-bottom: 1px solid #eee; display: flex; gap:10px; align-items: center">
        <button class="btn" style="background:#e8f0fe; color:#2563eb; border: 1px solid #bfd4ff" onclick="exploreUp()">⬆ Up</button>
        <input type="text" id="exploreCurrentPath" style="flex:1; padding: 5px; font-size:12px; border: 1px solid #ccc; border-radius:3px;" onkeypress="if(event.key==='Enter') fetchExplore(this.value)" />
    </div>
    <div class="modal-body" id="exploreBody">
        Loading...
    </div>
    <div class="modal-ftr">
      <button class="btn" onclick="document.getElementById('exploreModal').style.display='none'">Cancel</button>
      <button class="btn btn-primary" onclick="startScanFromExplore()">Scan Current Path</button>
    </div>
  </div>
</div>

<script>
let ALL_SCANS = [];
let scanData = null;
let navStack = [];
let currentNode = null;
let expandedPaths = new Set();
let activeTab  = 'tm';
let minSize    = 104857600;
let searchTerm = '';
let sortMode   = 'size';

// API Fetching
async function loadScans() {
    try {
        const res = await fetch('/api/history');
        if(!res.ok) throw new Error("Failed to load history");
        ALL_SCANS = await res.json();
        
        if (ALL_SCANS.length > 0) {
            initData(ALL_SCANS.length - 1);
        } else {
            document.getElementById('scanPath').textContent = "No saved scans. Click '+ New Scan' to begin.";
            openExploreMode();
        }
    } catch (e) {
        console.error(e);
        document.getElementById('scanPath').textContent = "Server Error. Is the backend running?";
    }
}

function initData(index) {
  const sel = document.getElementById('histSel');
  sel.innerHTML = '';
  ALL_SCANS.forEach((s,i)=>{
    const o=document.createElement('option');
    o.value=i;
    const nm = s.scan_path.replace(/\\/g,'/').split('/').filter(Boolean).pop() || s.scan_path;
    o.textContent = s.scan_time + '  ·  ' + nm;
    if(i === index) o.selected=true;
    sel.appendChild(o);
  });
  sel.onchange=()=>{
    scanData=ALL_SCANS[+sel.value];
    navStack=[]; currentNode=scanData.tree;
    expandedPaths.clear();
    refreshAll();
  };
  scanData = ALL_SCANS[index];
  navStack=[]; currentNode=scanData.tree;
  refreshAll();
}

function fmtSize(b){
  if(!b) return '0 B';
  const u=['B','KB','MB','GB','TB'];
  let i=0;
  while(b>=1024&&i<u.length-1){b/=1024;i++;}
  return b.toFixed(i===0?0:1)+' '+u[i];
}
function fmtNum(n){ return (n||0).toLocaleString(); }
function szCls(bytes, parentBytes){
  if(!parentBytes) return 'sz-md';
  const p=bytes/parentBytes;
  if(p>0.5) return 'sz-xl';
  if(p>0.25) return 'sz-lg';
  if(p>0.1)  return 'sz-md';
  if(p>0.02) return 'sz-sm';
  return 'sz-xs';
}

const PALETTE=['#dc2626','#ea580c','#d97706','#16a34a','#0284c7',
               '#7c3aed','#db2777','#0891b2','#65a30d','#9333ea',
               '#b45309','#0f766e','#1d4ed8','#6d28d9','#be123c'];
function col(i){ return PALETTE[i % PALETTE.length]; }

function refreshAll(){
  updateTopbar(); updateStats();
  renderBreadcrumb(); renderTree(); renderViz();
}

function updateTopbar(){
  document.getElementById('scanPath').textContent=scanData.scan_path;
  document.getElementById('scanMeta').textContent=
    'Scanned '+scanData.scan_time+' ('+scanData.duration_seconds+'s)';
}

function updateStats(){
  const t=scanData;
  const nm=t.scan_path.replace(/\\/g,'/').split('/').filter(Boolean).pop()||t.scan_path;
  document.getElementById('st-name').textContent=nm;
  document.getElementById('st-size').textContent=fmtSize(t.total_size);
  document.getElementById('st-files').textContent=fmtNum(t.total_files);
  document.getElementById('st-fldrs').textContent=fmtNum(t.total_folders);
  document.getElementById('st-free').textContent=t.disk_free?fmtSize(t.disk_free):'—';
  document.getElementById('st-dtotal').textContent=t.disk_total?fmtSize(t.disk_total):'—';
  document.getElementById('st-dur').textContent=t.duration_seconds+'s';
  if(t.disk_total>0){
    const pct=((t.disk_total-t.disk_free)/t.disk_total*100).toFixed(1);
    document.getElementById('st-pct').textContent=pct+'%';
    document.getElementById('diskFill').style.width=pct+'%';
  }
}

function renderBreadcrumb(){
  const bc=document.getElementById('breadcrumb');
  bc.innerHTML='';
  const stack=[scanData.tree,...navStack];
  stack.forEach((node,i)=>{
    if(i>0){ const s=document.createElement('span'); s.className='bc-sep'; s.textContent='›'; bc.appendChild(s); }
    const el=document.createElement('span');
    if(i===stack.length-1){
      el.className='bc-cur'; el.textContent=node.name;
    } else {
      el.className='bc-item'; el.textContent=node.name;
      el.onclick=()=>navigateToDepth(i);
    }
    bc.appendChild(el);
  });
}

function navigateToDepth(depth){
  if(depth===0){ navStack=[]; currentNode=scanData.tree; }
  else { navStack=navStack.slice(0,depth); currentNode=navStack[navStack.length-1]; }
  renderBreadcrumb(); renderTree(); renderViz();
}

function drillInto(node){
  if(!node.children||node.children.length===0) return;
  navStack.push(node);
  currentNode=node;
  expandedPaths.add(node.path);
  renderBreadcrumb(); renderTree(); renderViz();
}

function applyFilters(){
  minSize    = +document.getElementById('fSize').value;
  searchTerm = document.getElementById('fSearch').value.trim().toLowerCase();
  sortMode   = document.getElementById('fSort').value;
  renderTree(); renderViz();
}

function filterSort(children){
  if(!children) return [];
  let r=children.filter(c=>{
    if(minSize>0 && c.size<minSize) return false;
    if(searchTerm && !c.name.toLowerCase().includes(searchTerm)) return false;
    return true;
  });
  if(sortMode==='size')  r.sort((a,b)=>b.size-a.size);
  else if(sortMode==='name')  r.sort((a,b)=>a.name.localeCompare(b.name));
  else if(sortMode==='files') r.sort((a,b)=>b.file_count-a.file_count);
  return r;
}

function renderTree(){
  const c=document.getElementById('treeScroll');
  c.innerHTML='';
  if(!scanData) return;
  const maxD=+document.getElementById('fDepth').value;
  addTreeNode(c, scanData.tree, 0, maxD, scanData.tree.size);
}

function addTreeNode(container, node, depth, maxD, rootSz){
  if(depth>maxD) return;
  const row=document.createElement('div');
  row.className='ti'+(node===currentNode?' active':'');
  const ind=document.createElement('span');
  ind.className='ti-indent';
  ind.style.cssText='width:'+(depth*13+3)+'px;display:inline-block;flex-shrink:0';
  row.appendChild(ind);
  const hasKids=node.children&&node.children.length>0;
  const isExp=expandedPaths.has(node.path);
  const tog=document.createElement('span');
  tog.className='ti-tog';
  tog.textContent=hasKids?(isExp?'▼':'▶'):'·';
  row.appendChild(tog);
  const ico=document.createElement('span');
  ico.className='ti-icon';
  ico.textContent=node===currentNode?'📂':'📁';
  row.appendChild(ico);
  const nm=document.createElement('span');
  nm.className='ti-name';
  nm.textContent=node.name;
  row.appendChild(nm);
  const sz=document.createElement('span');
  sz.className='ti-size '+szCls(node.size, rootSz);
  sz.textContent=fmtSize(node.size);
  row.appendChild(sz);
  row.onclick=e=>{
    e.stopPropagation();
    if(hasKids){
      if(expandedPaths.has(node.path)) expandedPaths.delete(node.path);
      else expandedPaths.add(node.path);
    }
    drillInto(node);
  };
  container.appendChild(row);

  if(hasKids && isExp && depth<maxD){
    const kids=filterSort(node.children);
    for(const k of kids) addTreeNode(container, k, depth+1, maxD, rootSz);
    const hidden=node.children.length-kids.length;
    if(hidden>0){
      const more=document.createElement('div');
      more.style.cssText='padding:2px 0 2px '+(( depth+1)*13+3+14+20)+'px;font-size:10px;color:#94a3b8;font-style:italic';
      more.textContent='… '+hidden+' more (below filter threshold)';
      container.appendChild(more);
    }
  }
}

function collapseAll(){ expandedPaths.clear(); renderTree(); }

function switchTab(tab){
  activeTab=tab;
  document.getElementById('tab-tm').classList.toggle('active',tab==='tm');
  document.getElementById('tab-bar').classList.toggle('active',tab==='bar');
  document.getElementById('tab-top').classList.toggle('active',tab==='top');
  document.getElementById('pane-tm').classList.toggle('hidden',tab!=='tm');
  document.getElementById('pane-bar').classList.toggle('hidden',tab!=='bar');
  document.getElementById('pane-top').classList.toggle('hidden',tab!=='top');
  renderViz();
}
function renderViz(){ 
    if(!scanData) return;
    if(activeTab==='tm') renderTreemap(); 
    else if(activeTab==='bar') renderBarChart();
    else renderTopFiles();
}

function renderTopFiles() {
  const cnt=document.getElementById('filesContent');
  cnt.innerHTML='';
  if(!currentNode || !currentNode.top_files || currentNode.top_files.length === 0){
    cnt.innerHTML='<div style="padding:16px;color:#94a3b8;font-size:13px">No file data available for this folder.</div>';
    return;
  }
  currentNode.top_files.forEach((file,idx)=>{
    const row=document.createElement('div');
    row.className='file-row';
    row.innerHTML=`
      <div style="font-size:12px;color:#94a3b8;width:20px;text-align:right" title="Rank">${idx+1}.</div>
      <div class="file-name" title="${esc(file.name)}">📄 ${esc(file.name)}</div>
      <div class="file-path" title="${esc(file.path)}">${esc(file.path)}</div>
      <div class="file-sz ${szCls(file.size,currentNode.size)}">${fmtSize(file.size)}</div>
    `;
    cnt.appendChild(row);
  });
}

function squarify(items, x, y, w, h){
  if(!items||!items.length) return [];
  const total=items.reduce((s,i)=>s+i.size,0);
  if(total===0||w<=0||h<=0) return [];
  const area=w*h;
  const sc=[...items].sort((a,b)=>b.size-a.size).map(it=>({...it,_a:Math.max(it.size/total*area,1)}));
  const res=[];
  function worst(row,side){
    if(!row.length) return Infinity;
    const rs=row.reduce((s,r)=>s+r._a,0);
    const len=rs/side;
    return row.reduce((m,r)=>{
      const oth=r._a/rs*side;
      return Math.max(m, Math.max(len/oth,oth/len));
    },0);
  }
  function layout(row,rx,ry,rw,rh){
    const rs=row.reduce((s,r)=>s+r._a,0);
    const horiz=rw>=rh;
    const side=horiz?rh:rw;
    const len=rs/side;
    let off=0;
    for(const r of row){
      const frac=r._a/rs;
      if(horiz){
        res.push({node:r,x:rx,     y:ry+off,  w:len,      h:frac*side});
        off+=frac*side;
      } else {
        res.push({node:r,x:rx+off, y:ry,      w:frac*side,h:len});
        off+=frac*side;
      }
    }
    return horiz?{x:rx+len,y:ry,w:rw-len,h:rh}:{x:rx,y:ry+len,w:rw,h:rh-len};
  }
  let rx=x,ry=y,rw=w,rh=h,row=[];
  for(const item of sc){
    const side=(rw>=rh)?rh:rw;
    if(!row.length){ row.push(item); continue; }
    const wWith=worst([...row,item],side);
    const wOut =worst(row,side);
    if(wWith<=wOut){ row.push(item); }
    else{
      const rem=layout(row,rx,ry,rw,rh);
      rx=rem.x;ry=rem.y;rw=rem.w;rh=rem.h;
      row=[item];
    }
  }
  if(row.length) layout(row,rx,ry,rw,rh);
  return res;
}

function renderTreemap(){
  const svg=document.getElementById('treemap-svg');
  const W=svg.parentElement.clientWidth||400;
  const H=svg.parentElement.clientHeight-24||300;
  if(W<10||H<10){ requestAnimationFrame(renderTreemap); return; }
  svg.setAttribute('viewBox',`0 0 ${W} ${H}`);
  svg.setAttribute('width',W); svg.setAttribute('height',H);
  svg.innerHTML='';
  const kids=filterSort(currentNode.children||[]);
  if(!kids.length){
    const t=document.createElementNS('http://www.w3.org/2000/svg','text');
    t.setAttribute('x',W/2);t.setAttribute('y',H/2);
    t.setAttribute('text-anchor','middle');t.setAttribute('fill','#94a3b8');
    t.setAttribute('font-size','13');t.setAttribute('font-family','Segoe UI,sans-serif');
    t.textContent='No subfolders match the current filter';
    svg.appendChild(t); return;
  }
  const PAD=2;
  const cells=squarify(kids,PAD,PAD,W-PAD*2,H-PAD*2);
  cells.forEach(({node,x,y,w,h},idx)=>{
    if(w<2||h<2) return;
    const c=nodeColor(idx);
    const g=document.createElementNS('http://www.w3.org/2000/svg','g');
    g.setAttribute('class','tm-cell');
    const rect=document.createElementNS('http://www.w3.org/2000/svg','rect');
    rect.setAttribute('x',x);rect.setAttribute('y',y);
    rect.setAttribute('width',Math.max(0,w-2));rect.setAttribute('height',Math.max(0,h-2));
    rect.setAttribute('rx','4');rect.setAttribute('fill',c);
    g.appendChild(rect);
    const maxCh=Math.max(2,Math.floor(w/7.5));
    function addTxt(text,ay,fs,opacity){
      if(w<30||h<12) return;
      const t2=document.createElementNS('http://www.w3.org/2000/svg','text');
      t2.setAttribute('x',x+5);t2.setAttribute('y',y+ay);
      t2.setAttribute('fill',opacity?'rgba(255,255,255,'+opacity+')':'white');
      t2.setAttribute('font-size',Math.min(fs,w*0.12,h*0.28));
      t2.setAttribute('font-weight','700');
      t2.setAttribute('font-family','Segoe UI,sans-serif');
      t2.setAttribute('pointer-events','none');
      t2.textContent=text.length>maxCh?text.slice(0,maxCh-1)+'…':text;
      g.appendChild(t2);
    }
    if(h>18) addTxt(node.name, Math.min(17,h*0.38), 12, null);
    if(h>32) addTxt(fmtSize(node.size), Math.min(30,h*0.63), 11, '0.85');
    if(h>46){
      const pct=currentNode.size>0?(node.size/currentNode.size*100).toFixed(1):'?';
      addTxt(pct+'%', Math.min(43,h*0.85), 10, '0.6');
    }
    g.addEventListener('click',()=>drillInto(node));
    g.addEventListener('mouseenter',e=>showTT(e,node));
    g.addEventListener('mousemove',moveTT);
    g.addEventListener('mouseleave',hideTT);
    svg.appendChild(g);
  });
}

function nodeColor(i){ return PALETTE[i%PALETTE.length]; }

function renderBarChart(){
  const cnt=document.getElementById('barContent');
  cnt.innerHTML='';
  const kids=filterSort(currentNode.children||[]);
  if(!kids.length){
    cnt.innerHTML='<div style="padding:16px;color:#94a3b8;font-size:13px">No subfolders match the current filter.</div>';
    return;
  }
  const maxSz=kids[0].size||1;
  kids.forEach((node,idx)=>{
    const pct=currentNode.size>0?(node.size/currentNode.size*100).toFixed(1):0;
    const bPct=(node.size/maxSz*100).toFixed(1);
    const c=nodeColor(idx);
    const row=document.createElement('div');
    row.className='bar-row';
    row.innerHTML=
      '<div class="bar-lbl" title="'+esc(node.name)+'">📁 '+esc(node.name)+'</div>'+
      '<div class="bar-wrap"><div class="bar-fill" style="width:'+bPct+'%;background:'+c+'">'+
        '<span>'+(+bPct>25?esc(node.name):'')+'</span></div></div>'+
      '<div class="bar-sz '+szCls(node.size,currentNode.size)+'">'+fmtSize(node.size)+'</div>'+
      '<div class="bar-pct">'+pct+'%</div>';
    row.onclick=()=>drillInto(node);
    row.addEventListener('mouseenter',e=>showTT(e,node));
    row.addEventListener('mousemove',moveTT);
    row.addEventListener('mouseleave',hideTT);
    cnt.appendChild(row);
  });
}
function esc(s){ const d=document.createElement('div'); d.textContent=s; return d.innerHTML; }

function showTT(e,node){
  const tt=document.getElementById('tt');
  document.getElementById('tt-name').textContent=node.name;
  document.getElementById('tt-size').textContent=fmtSize(node.size);
  const own=node.size-(node.children||[]).reduce((s,c)=>s+c.size,0);
  document.getElementById('tt-own').textContent=fmtSize(Math.max(0,own));
  document.getElementById('tt-files').textContent=fmtNum(node.file_count);
  document.getElementById('tt-fldrs').textContent=fmtNum(node.folder_count);
  const pct=currentNode.size>0?(node.size/currentNode.size*100).toFixed(1):0;
  document.getElementById('tt-pct').textContent=pct+'%';
  tt.style.display='block';
  moveTT(e);
}
function moveTT(e){
  const tt=document.getElementById('tt');
  let l=e.clientX+14, t=e.clientY-10;
  if(l+240>window.innerWidth)  l=e.clientX-240;
  if(t+170>window.innerHeight) t=e.clientY-170;
  tt.style.left=l+'px'; tt.style.top=t+'px';
}
function hideTT(){ document.getElementById('tt').style.display='none'; }

function setupResize(){
  const h=document.getElementById('rh');
  const p=document.getElementById('treePanel');
  let drag=false,sx=0,sw=0;
  h.addEventListener('mousedown',e=>{ drag=true;sx=e.clientX;sw=p.offsetWidth;
    document.body.style.cursor='col-resize';document.body.style.userSelect='none'; });
  document.addEventListener('mousemove',e=>{
    if(!drag) return;
    p.style.width=Math.min(600,Math.max(180,sw+e.clientX-sx))+'px';
    if(activeTab==='tm') renderTreemap();
  });
  document.addEventListener('mouseup',()=>{
    drag=false;document.body.style.cursor='';document.body.style.userSelect='';
  });
}
new ResizeObserver(()=>{ if(activeTab==='tm') renderTreemap(); }).observe(document.getElementById('pane-tm'));

// ── EXPLORE API ────────────────────────────────────────────────────────
let currentExplorePath = "";
async function openExploreMode() {
    document.getElementById('exploreModal').style.display='flex';
    fetchExplore("");
}
async function fetchExplore(path) {
    try {
        currentExplorePath = path.trim();
        document.getElementById('exploreCurrentPath').value = currentExplorePath;
        const res = await fetch('/api/explore?path=' + encodeURIComponent(currentExplorePath));
        const data = await res.json();
        const eb = document.getElementById('exploreBody');
        eb.innerHTML = '';
        if(data.error) {
            eb.innerHTML = `<div style="color:red">Error: ${esc(data.error)}</div>`;
            return;
        }
        data.items.forEach(it => {
            const row = document.createElement('div');
            row.className = 'explore-ti';
            row.innerHTML = `📁 ${esc(it.name)}`;
            row.onclick = () => fetchExplore(it.path);
            eb.appendChild(row);
        });
        if(data.items.length === 0) {
            eb.innerHTML = `<div style="color:#999;font-style:italic">Empty folder</div>`;
        }
    } catch(e) {
        document.getElementById('exploreBody').innerHTML = `<div style="color:red">Connection error</div>`;
    }
}
function exploreUp() {
    if(!currentExplorePath) return;
    let parts = currentExplorePath.split(/[/\\]/);
    if(parts.length > 0 && !parts[parts.length-1]) parts.pop();
    parts.pop();
    let newPath = parts.join('\\');
    if(!newPath) newPath = "";
    if(newPath.endsWith(":")) newPath += "\\";
    fetchExplore(newPath);
}
async function startScanFromExplore() {
    let p = document.getElementById('exploreCurrentPath').value.trim();
    if(!p) { alert("Please set a valid folder path to scan"); return; }
    document.getElementById('exploreModal').style.display='none';
    document.getElementById('loader').style.display='inline-block';
    try {
        const res = await fetch('/api/scan', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({path: p})
        });
        const scanRes = await res.json();
        if (res.ok) {
            ALL_SCANS.push(scanRes);
            initData(ALL_SCANS.length - 1);
        } else {
            alert("Scan failed: " + (scanRes.error || "Unknown"));
        }
    } catch(e) { alert("Server connection failed during scan."); } 
    finally { document.getElementById('loader').style.display='none'; }
}

window.addEventListener('DOMContentLoaded', () => {
    setupResize();
    loadScans();
});
</script>
</body>
</html>
"""

# ─────────────────────────────────────────────────────────────────────────────
# DATABASE
# ─────────────────────────────────────────────────────────────────────────────

def init_db(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute("PRAGMA journal_mode=WAL")
    except Exception:
        pass
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS scans (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            scan_path     TEXT    NOT NULL,
            scan_time     TEXT    NOT NULL,
            duration_sec  REAL,
            total_size    INTEGER,
            total_files   INTEGER,
            total_folders INTEGER,
            disk_total    INTEGER,
            disk_free     INTEGER
        );
        CREATE TABLE IF NOT EXISTS folders (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            scan_id       INTEGER NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
            parent_id     INTEGER REFERENCES folders(id),
            name          TEXT    NOT NULL,
            path          TEXT    NOT NULL,
            depth         INTEGER NOT NULL DEFAULT 0,
            size          INTEGER NOT NULL DEFAULT 0,
            file_count    INTEGER NOT NULL DEFAULT 0,
            folder_count  INTEGER NOT NULL DEFAULT 0,
            errors        INTEGER NOT NULL DEFAULT 0,
            top_files     TEXT    NOT NULL DEFAULT '[]'
        );
        CREATE INDEX IF NOT EXISTS idx_f_scan   ON folders(scan_id);
        CREATE INDEX IF NOT EXISTS idx_f_parent ON folders(parent_id);
        CREATE INDEX IF NOT EXISTS idx_f_path   ON folders(scan_id, path);
    """)
    conn.commit()
    try:
        conn.execute("ALTER TABLE folders ADD COLUMN top_files TEXT DEFAULT '[]'")
    except Exception:
        pass
    return conn

def save_to_db(conn: sqlite3.Connection, tree: dict, meta: dict) -> int:
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO scans (scan_path, scan_time, duration_sec, total_size,
                           total_files, total_folders, disk_total, disk_free)
        VALUES (?,?,?,?,?,?,?,?)
    """, (
        meta["scan_path"], meta["scan_time"], meta["duration_seconds"],
        meta["total_size"], meta["total_files"], meta["total_folders"],
        meta["disk_total"], meta["disk_free"],
    ))
    scan_id = cur.lastrowid

    queue = [(tree, None, 0)]
    while queue:
        node, parent_db_id, depth = queue.pop(0)
        cur.execute("""
            INSERT INTO folders (scan_id, parent_id, name, path, depth,
                                 size, file_count, folder_count, errors, top_files)
            VALUES (?,?,?,?,?,?,?,?,?,?)
        """, (
            scan_id, parent_db_id, node["name"], node["path"], depth,
            node["size"], node["file_count"], node["folder_count"],
            node.get("errors", 0), json.dumps(node.get("top_files", []))
        ))
        db_id = cur.lastrowid
        for child in node.get("children", []):
            queue.append((child, db_id, depth + 1))

    conn.commit()
    return scan_id

def load_scan(conn: sqlite3.Connection, scan_id: int) -> dict:
    cur = conn.cursor()
    row = cur.execute("""
        SELECT scan_path, scan_time, duration_sec, total_size,
               total_files, total_folders, disk_total, disk_free
        FROM scans WHERE id = ?
    """, (scan_id,)).fetchone()
    if not row:
        return None

    rows = cur.execute("""
        SELECT id, parent_id, name, path, depth,
               size, file_count, folder_count, errors, top_files
        FROM folders WHERE scan_id = ? ORDER BY id
    """, (scan_id,)).fetchall()

    nodes = {}
    root = None
    for r in rows:
        nid, pid, name, path, depth, size, fc, fdc, err, top_files = r
        try:
            tf = json.loads(top_files) if top_files else []
        except:
            tf = []
        node = {
            "name": name, "path": path, "depth": depth,
            "size": size, "file_count": fc, "folder_count": fdc,
            "errors": err, "top_files": tf, "children": [],
        }
        nodes[nid] = node
        if pid is None:
            root = node
        elif pid in nodes:
            nodes[pid]["children"].append(node)

    return {
        "scan_path":        row[0],
        "scan_time":        row[1],
        "duration_seconds": row[2],
        "total_size":       row[3],
        "total_files":      row[4],
        "total_folders":    row[5],
        "disk_total":       row[6],
        "disk_free":        row[7],
        "tree":             root,
    }

def load_all_scans(conn: sqlite3.Connection) -> list:
    ids = [r[0] for r in conn.execute("SELECT id FROM scans ORDER BY id").fetchall()]
    return [load_scan(conn, i) for i in ids]

# ─────────────────────────────────────────────────────────────────────────────
# DIRECTORY SCANNER
# ─────────────────────────────────────────────────────────────────────────────

def scan_directory(root_path: Path, log_fn=print) -> dict:
    def _scan(path: Path, depth: int = 0) -> dict:
        node = {
            "name":         path.name or str(path),
            "path":         str(path),
            "size":         0,
            "file_count":   0,
            "folder_count": 0,
            "children":     [],
            "top_files":    [],
            "errors":       0,
        }
        try:
            entries = list(os.scandir(path))
        except PermissionError:
            node["errors"] = 1
            return node
        except Exception:
            node["errors"] = 1
            return node

        for entry in entries:
            try:
                if entry.is_symlink():
                    continue
                if entry.is_dir(follow_symlinks=False):
                    child = _scan(Path(entry.path), depth + 1)
                    node["children"].append(child)
                    node["size"]         += child["size"]
                    node["file_count"]   += child["file_count"]
                    node["folder_count"] += 1 + child["folder_count"]
                    node["top_files"].extend(child.get("top_files", []))
                elif entry.is_file(follow_symlinks=False):
                    try:
                        sz = entry.stat().st_size
                        node["size"]       += sz
                        node["file_count"] += 1
                        node["top_files"].append({"name": entry.name, "size": sz, "path": entry.path})
                    except (PermissionError, OSError):
                        pass
            except Exception:
                pass

        node["top_files"].sort(key=lambda x: x["size"], reverse=True)
        node["top_files"] = node["top_files"][:10]
        node["children"].sort(key=lambda c: c["size"], reverse=True)
        return node

    log_fn(f"Scanning: {root_path}")
    tree = _scan(root_path)
    tree["name"] = root_path.name or str(root_path)
    return tree

def get_disk_info(path: Path) -> dict:
    try:
        u = shutil.disk_usage(str(path))
        return {"total": u.total, "used": u.used, "free": u.free}
    except Exception:
        return {"total": 0, "used": 0, "free": 0}

def fmt_size(b: int) -> str:
    for u in ["B", "KB", "MB", "GB", "TB"]:
        if b < 1024:
            return f"{b:.1f} {u}"
        b /= 1024
    return f"{b:.1f} PB"

# ─────────────────────────────────────────────────────────────────────────────
# HTTP SERVER & API
# ─────────────────────────────────────────────────────────────────────────────

DB_PATH = None

class AnalyzerHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        super().end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/":
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            self.wfile.write(HTML_TEMPLATE.encode("utf-8"))

        elif path == "/api/history":
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            conn = init_db(DB_PATH)
            scans = load_all_scans(conn)
            conn.close()
            self.wfile.write(json.dumps(scans).encode("utf-8"))

        elif path == "/api/explore":
            qs = urllib.parse.parse_qs(parsed.query)
            target = qs.get("path", [""])[0]
            
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            
            try:
                if not target:
                    # List Windows drives if empty path or root
                    import string
                    from ctypes import windll
                    drives = []
                    bitmask = windll.kernel32.GetLogicalDrives()
                    for letter in string.ascii_uppercase:
                        if bitmask & 1:
                            drives.append(f"{letter}:\\")
                        bitmask >>= 1
                    self.wfile.write(json.dumps({"items": [{"name": d, "path": d, "is_dir": True} for d in drives]}).encode('utf-8'))
                else:
                    items = []
                    p = Path(target)
                    if p.exists() and p.is_dir():
                        for e in os.scandir(p):
                            if e.is_dir(follow_symlinks=False):
                                items.append({"name": e.name, "path": e.path, "is_dir": True})
                        # Sort natural alphabetical
                        items.sort(key=lambda x: x["name"].lower())
                    self.wfile.write(json.dumps({"items": items}).encode('utf-8'))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/scan":
            length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(length)
            req = json.loads(body)
            target = req.get("path", "")
            
            p = Path(target)
            if p.exists() and p.is_dir():
                start_time = datetime.now()
                sys.setrecursionlimit(15000)
                tree = scan_directory(p)
                disk = get_disk_info(p)
                duration = round((datetime.now() - start_time).total_seconds(), 1)
                
                meta = {
                    "scan_path": str(p),
                    "scan_time": start_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "duration_seconds": duration,
                    "total_size": tree["size"],
                    "total_files": tree["file_count"],
                    "total_folders": tree["folder_count"],
                    "disk_total": disk["total"],
                    "disk_free": disk["free"],
                }
                
                conn = init_db(DB_PATH)
                scan_id = save_to_db(conn, tree, meta)
                scan_data = load_scan(conn, scan_id)
                conn.close()
                
                self.send_response(200)
                self.send_header("Content-type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(scan_data).encode("utf-8"))
            else:
                self.send_response(400)
                self.send_header("Content-type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"error": "Invalid or missing directory"}).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True

def main():
    global DB_PATH
    os.system("cls" if os.name == "nt" else "clear")
    script_dir = Path(__file__).parent
    output_dir = script_dir / "disk_analyzer_output"
    output_dir.mkdir(exist_ok=True)
    DB_PATH = output_dir / DB_NAME
    
    port = 8000
    try:
        server = ThreadingHTTPServer(("", port), AnalyzerHandler)
        print("="*60)
        print(f"  {SCRIPT_NAME}  v{VERSION}")
        print(f"  Local Web Server active on: http://localhost:{port}")
        print("="*60)
        
        webbrowser.open(f"http://localhost:{port}")
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
        server.server_close()
    except Exception as e:
        print(f"Error starting server: {e}")

if __name__ == "__main__":
    main()
