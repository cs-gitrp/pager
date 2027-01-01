"""Play a recording back, without Docker:   python -m pager_replay.play RECORDING [--work DIR] [--kube DIR]

Prometheus, Loki, Tempo, etcd and a Kubernetes API answer from one folder, as plain programs of the same versions that recorded it. They keep running until
you press Ctrl+C. Prints where to ask. "Now" is the end of the recording. Nothing can be changed: the reader's key can't write, and can't see secrets.

A recording holds metrics.tar.gz, logs.tar.gz, traces.tar.gz, kubernetes.jsonl.gz and manifest.json (see pager_bench.run). Linux, standard library only.
"""
from __future__ import annotations
import argparse
import base64
import contextlib
import gzip
import hashlib
import json
import os
import secrets
import shutil
import ssl
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from .front import front

HUB = "https://github.com/"
PROGRAMS = {      # name: (address, sha256, the program inside)
    "prometheus": (HUB + "prometheus/prometheus/releases/download/v3.17.0/prometheus-3.17.0.linux-amd64.tar.gz", "9a73a05033c76ccec9dba2285eabdd897d347186908fa79417356f915fdb9427", "prometheus"),
    "loki": (HUB + "grafana/loki/releases/download/v3.7.11/loki-linux-amd64.zip", "85063c20203a7c1f24c2eaab3b057ae088a849118a1ee7828351785ce195af79", "loki-linux-amd64"),
    "tempo": (HUB + "grafana/tempo/releases/download/v2.10.11/tempo_2.10.11_linux_amd64.tar.gz", "32ccf54606afe03e056b36de7ad9a58b3a6bfb36fe572db96cdc7113cc7dd5e4", "tempo"),
    "etcd": (HUB + "etcd-io/etcd/releases/download/v3.6.18/etcd-v3.6.18-linux-amd64.tar.gz", "3482439e0971c6f538b477356fc86825c3a792d2a8d5e67b15550b552e35f3cb", "etcd"),
}
YEARS = "876000h"     # nothing in a recording ever gets too old

LOKI = """
auth_enabled: false
server: {{ http_listen_address: 127.0.0.1, http_listen_port: {port}, grpc_listen_address: 127.0.0.1, grpc_listen_port: {rpc}, log_level: warn }}
common:
  instance_addr: 127.0.0.1
  path_prefix: {data}
  replication_factor: 1
  ring: {{ kvstore: {{ store: inmemory }} }}
  storage: {{ filesystem: {{ chunks_directory: {data}/chunks, rules_directory: {data}/rules }} }}
schema_config:
  configs:
    - {{ from: "2024-04-01", store: tsdb, object_store: filesystem, schema: v13, index: {{ prefix: index_, period: 24h }} }}
ingester: {{ wal: {{ disk_full_threshold: 0 }} }}
limits_config: {{ allow_structured_metadata: true, reject_old_samples: false }}
analytics: {{ reporting_enabled: false }}
"""
TEMPO = """
server: {{ http_listen_address: 127.0.0.1, http_listen_port: {port}, grpc_listen_address: 127.0.0.1, grpc_listen_port: {rpc}, log_level: warn }}
distributor: {{ receivers: {{ otlp: {{ protocols: {{ grpc: {{ endpoint: "127.0.0.1:{otlp}" }} }} }} }} }}
compactor: {{ compaction: {{ block_retention: {years} }} }}
storage:
  trace: {{ backend: local, local: {{ path: {data}/blocks }}, wal: {{ path: {data}/wal }}, blocklist_poll: 5s }}
usage_report: {{ reporting_enabled: false }}
"""
# What the reader may see: all there is, except secrets.
READER = {
    "apiVersion": "rbac.authorization.k8s.io/v1", "kind": "ClusterRole", "metadata": {"name": "pager-reader"},
    "rules": [
        {"apiGroups": [""], "resources": ["pods", "services", "endpoints", "nodes", "namespaces", "events", "configmaps", "persistentvolumes", "persistentvolumeclaims",
                                          "replicationcontrollers", "serviceaccounts", "limitranges", "resourcequotas", "pods/status", "nodes/status"], "verbs": ["get", "list", "watch"]},
        {"apiGroups": ["apps", "batch", "autoscaling", "policy", "networking.k8s.io", "discovery.k8s.io", "events.k8s.io", "storage.k8s.io", "rbac.authorization.k8s.io",
                       "scheduling.k8s.io", "coordination.k8s.io"], "resources": ["*"], "verbs": ["get", "list", "watch"]},
    ],
}


def fetch(name: str, into: Path) -> Path:
    """The program, downloaded once and checked."""
    url, sha, inside = PROGRAMS[name]
    done = into / name
    if done.exists():
        return done
    into.mkdir(parents=True, exist_ok=True)
    pack = into / url.rsplit("/", 1)[1]
    with urllib.request.urlopen(url, timeout=300) as r, pack.open("wb") as f:
        shutil.copyfileobj(r, f)
    found = hashlib.sha256(pack.read_bytes()).hexdigest()
    if found != sha:
        pack.unlink()
        raise RuntimeError(f"{url} is not the file we expect: {found}")
    if pack.suffix == ".zip":
        with zipfile.ZipFile(pack) as z:
            done.write_bytes(z.read(inside))
    else:
        with tarfile.open(pack) as t:
            member = next(m for m in t if m.isfile() and Path(m.name).name == inside)
            found_in = t.extractfile(member)
            assert found_in                                      # it is a file: we just looked
            done.write_bytes(found_in.read())
    done.chmod(0o755)
    pack.unlink()
    return done


def ask(url: str, data=None, headers=None, method=None, context=None, timeout=60) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers or {}, method=method), timeout=timeout, context=context) as r:
        return r.read()


def until(what: str, check, limit=180, proc=None, log: Path | None = None):
    end, why = time.time() + limit, None
    while time.time() < end:
        if proc and proc.poll() is not None:
            break
        try:
            if check():
                return
        except OSError as e:
            why = e
        time.sleep(0.5)
    raise RuntimeError(f"{what} doesn't answer: {why}\n" + (log.read_text(errors="replace")[-3000:] if log else ""))


@contextlib.contextmanager
def playing(recording: Path, work: Path, kube: Path | None = None, port: int = 0):
    """Everything started, filled and checked. Yields {prometheus, loki, tempo, now, kubeconfig, kubectl}; stops it all afterwards. port: the first of 13 free ones."""
    work.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((recording / "manifest.json").read_text())
    now, port, running, fronts, logs = manifest["end"], port or 41000, [], [], work / "output"
    logs.mkdir(exist_ok=True)

    def start(name, *args, env=None):
        log = logs / f"{name}.log"
        proc = subprocess.Popen([str(a) for a in args], stdout=log.open("wb"), stderr=subprocess.STDOUT, env={**os.environ, **(env or {})})
        running.append(proc)
        return proc, log

    try:
        for pack in ("metrics", "logs", "traces"):
            with tarfile.open(recording / f"{pack}.tar.gz") as t:
                t.extractall(work / pack, filter="data")
        bins = work.parent / "programs"
        metrics = next(p for p in (work / "metrics").iterdir() if p.is_dir())
        (work / "prometheus.yml").write_text("global: { scrape_interval: 1h }\n")
        (work / "loki.yaml").write_text(LOKI.format(port=port + 1, rpc=port + 2, data=work / "logs" / "loki"))
        (work / "tempo.yaml").write_text(TEMPO.format(port=port + 3, rpc=port + 4, otlp=port + 5, data=work / "traces" / "tempo", years=YEARS))
        p, plog = start("prometheus", fetch("prometheus", bins), f"--config.file={work / 'prometheus.yml'}", f"--storage.tsdb.path={metrics}",
                        "--storage.tsdb.retention.time=100y", f"--web.listen-address=127.0.0.1:{port}")
        l, llog = start("loki", fetch("loki", bins), f"-config.file={work / 'loki.yaml'}")
        t, tlog = start("tempo", fetch("tempo", bins), f"-config.file={work / 'tempo.yaml'}")
        stores = {"prometheus": f"http://127.0.0.1:{port}", "loki": f"http://127.0.0.1:{port + 1}", "tempo": f"http://127.0.0.1:{port + 3}"}
        until("Prometheus", lambda: ask(stores["prometheus"] + "/-/ready"), proc=p, log=plog)
        until("Loki", lambda: b"ready" in ask(stores["loki"] + "/ready"), proc=l, log=llog)
        until("Tempo", lambda: b"ready" in ask(stores["tempo"] + "/ready"), proc=t, log=tlog)
        out = {"now": now}
        for i, (name, url) in enumerate(stores.items()):
            out[name], server = front(url, now, port + 10 + i)
            fronts.append(server)
        if kube and (recording / "kubernetes.jsonl.gz").exists():
            out |= {"kubeconfig": str(kubernetes(recording, work, kube, now, port + 6, start, bins)), "kubectl": str((kube / "kubectl").resolve())}
        yield out
    finally:
        for server in fronts:
            server.shutdown()
        for proc in reversed(running):
            proc.terminate()
        for proc in running:
            try:
                proc.wait(20)
            except subprocess.TimeoutExpired:
                proc.kill()


def kubernetes(recording: Path, work: Path, kube: Path, now: int, port: int, start, bins: Path) -> Path:
    """The cluster's own database, filled again key by key, with a real API server before it and nothing behind it that could move."""
    db, ours = f"http://127.0.0.1:{port}", subprocess.run([kube / "kube-apiserver", "--version"], capture_output=True, text=True, check=True).stdout.split()[-1]
    theirs = json.loads((recording / "manifest.json").read_text())["kubernetes"]
    if ours != theirs:
        raise RuntimeError(f"the cluster ran Kubernetes {theirs}, this API server is {ours}")
    e, elog = start("etcd", fetch("etcd", bins), "--data-dir", work / "etcd", "--listen-client-urls", db, "--advertise-client-urls", db,
                    "--listen-peer-urls", f"http://127.0.0.1:{port + 1}", "--initial-advertise-peer-urls", f"http://127.0.0.1:{port + 1}",
                    "--initial-cluster", f"default=http://127.0.0.1:{port + 1}", "--log-level", "warn")
    until("etcd", lambda: b"true" in ask(db + "/health"), proc=e, log=elog)
    batch: list[dict] = []

    def put():
        if batch:
            ask(db + "/v3/kv/txn", json.dumps({"success": [{"requestPut": kv} for kv in batch]}).encode())
            batch.clear()
    with gzip.open(recording / "kubernetes.jsonl.gz", "rt") as lines:        # sorted by the order in which each was last changed
        for line in lines:
            batch.append(json.loads(line))
            if len(batch) == 50:
                put()
    put()
    keys, admin, reader = work / "keys", secrets.token_hex(24), secrets.token_hex(24)
    keys.mkdir(exist_ok=True)
    subprocess.run(["openssl", "genrsa", "-out", str(keys / "accounts.key"), "2048"], check=True, capture_output=True)
    (keys / "tokens.csv").write_text(f'{admin},pager-admin,pager-admin,"system:masters"\n{reader},pager-reader,pager-reader\n')
    (keys / "tokens.csv").chmod(0o600)
    env = {"PAGER_NOW": str(now)}
    a, alog = start("kube-apiserver", kube / "kube-apiserver", f"--etcd-servers={db}", "--bind-address=127.0.0.1", f"--secure-port={port + 2}", f"--cert-dir={keys}",
                    f"--token-auth-file={keys / 'tokens.csv'}", "--authorization-mode=RBAC", "--service-cluster-ip-range=10.96.0.0/16", "--endpoint-reconciler-type=none",
                    "--service-account-issuer=https://kubernetes.default.svc.cluster.local", f"--service-account-key-file={keys / 'accounts.key'}",
                    f"--service-account-signing-key-file={keys / 'accounts.key'}", "--allow-privileged=true", "--anonymous-auth=false", "--event-ttl=876000h", env=env)
    api, trust = f"https://127.0.0.1:{port + 2}", ssl._create_unverified_context()       # noqa: S323 - our own server on this machine
    boss = {"Authorization": f"Bearer {admin}", "Content-Type": "application/json"}
    until("the Kubernetes API", lambda: ask(api + "/readyz", headers=boss, context=trust) == b"ok", proc=a, log=alog)
    roles = api + "/apis/rbac.authorization.k8s.io/v1"
    ask(roles + "/clusterroles", json.dumps(READER).encode(), boss, "POST", trust)
    ask(roles + "/clusterrolebindings", json.dumps({
        "apiVersion": "rbac.authorization.k8s.io/v1", "kind": "ClusterRoleBinding", "metadata": {"name": "pager-reader"},
        "roleRef": {"apiGroup": "rbac.authorization.k8s.io", "kind": "ClusterRole", "name": "pager-reader"},
        "subjects": [{"apiGroup": "rbac.authorization.k8s.io", "kind": "User", "name": "pager-reader"}]}).encode(), boss, "POST", trust)
    config = work / "kubeconfig"
    config.write_text(json.dumps({
        "apiVersion": "v1", "kind": "Config", "current-context": "recording",
        "clusters": [{"name": "recording", "cluster": {"server": api, "insecure-skip-tls-verify": True}}],
        "contexts": [{"name": "recording", "context": {"cluster": "recording", "user": "reader"}}],
        "users": [{"name": "reader", "user": {"token": reader}}]}))
    config.chmod(0o600)
    check(api, trust, reader)
    return config


def check(api, trust, reader):
    """The promise in one place: the reader's key reads, can't write, can't see secrets."""
    me = {"Authorization": f"Bearer {reader}", "Content-Type": "application/json"}
    until("the reader's rights", lambda: ask(api + "/api/v1/namespaces/default/pods?limit=1", headers=me, context=trust), limit=30)
    for what, method, path, body in (
            ("delete a pod", "DELETE", "/api/v1/namespaces/default/pods/none", None), ("read secrets", "GET", "/api/v1/namespaces/default/secrets", None),
            ("change a deployment", "PATCH", "/apis/apps/v1/namespaces/default/deployments/checkout", b"{}")):
        try:
            ask(api + path, body, me | ({"Content-Type": "application/merge-patch+json"} if body else {}), method, trust)
        except urllib.error.HTTPError as e:
            if e.code == 403:
                continue
            raise
        raise RuntimeError(f"the reader's key could {what}")


def packed_keys(found: dict) -> list[dict]:
    """What `etcdctl get /registry --prefix -w json` said -> the lines of kubernetes.jsonl.gz: no secrets, in the order of the last change."""
    keep = [kv for kv in found["kvs"] if not base64.b64decode(kv["key"]).startswith((b"/registry/secrets/", b"/registry/masterleases/"))]
    return [{"key": kv["key"], "value": kv.get("value", "")} for kv in sorted(keep, key=lambda kv: int(kv["mod_revision"]))]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("recording", type=Path)
    p.add_argument("--work", type=Path, default=Path("/tmp/pager-play/work"))
    p.add_argument("--kube", type=Path, help="folder with kubectl and kube-apiserver from clock/build.sh")
    a = p.parse_args()
    with playing(a.recording, a.work, a.kube) as where:
        print(json.dumps(where, indent=1), flush=True)
        try:
            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            sys.exit(0)


if __name__ == "__main__":
    main()
