"""Fixes to try on a broken copy, each on its own fresh machine (plan step 11, ADR 0010).

Only things an engineer on call really does. What each one gives is measured, never assumed: the words here promise nothing.
"""
from __future__ import annotations
import json

# The shop's own parts that a restart of everything touches: not the visitors, not our measuring tools.
PARTS = ("accounting ad astronomy-db cart checkout currency email fraud-detection frontend frontend-proxy image-provider kafka payment "
         "product-catalog quote recommendation shipping valkey-cart").split()


def fixes(run) -> dict:
    """run = the bench's own module (its sh, node, WAYS). -> {fault: {id: (words, kind, do it)}}"""
    sh = run.sh

    def restart(*apps):
        def go():
            for app in apps:
                sh(f"kubectl rollout restart deploy/{app}")
            for app in apps:
                sh(f"kubectl rollout status deploy/{app} --timeout=240s")
        return go

    def scale(app, n):
        return lambda: sh(f"kubectl scale deploy/{app} --replicas={n} && kubectl rollout status deploy/{app} --timeout=120s")

    def more_memory(app):
        def go():
            now = json.loads(sh(f"kubectl get deploy/{app} -o json"))["spec"]["template"]["spec"]["containers"][0]["resources"]["limits"]["memory"]
            assert now.endswith("Mi"), now
            sh(f"kubectl set resources deploy/{app} --limits=memory={2 * int(now[:-2])}Mi && kubectl rollout status deploy/{app} --timeout=120s")
        return go

    return {
        "database-slow": {
            "undo": ("Put the product database's settings back", "undo", run.WAYS["database-slow"][1]),
            "nothing": ("Do nothing", "nothing", lambda: None),
            "restart-database": ("Restart the product database", "restart", restart("astronomy-db")),
            "restart-products": ("Restart products", "restart", restart("product-catalog")),
            "two-products": ("Run twice as many copies of products", "scale", scale("product-catalog", 2)),
            "memory-products": ("Give products more memory", "limit", more_memory("product-catalog")),
            "restart-checkout": ("Restart checkout", "restart", restart("checkout")),
            "restart-all": ("Restart the whole shop", "restart", restart(*PARTS)),
        },
        "payment-link": {
            "undo": ("Open the line from checkout to card payments", "undo", lambda: run.node(f"iptables -D {run.BLOCKED.pop()}")),
            "nothing": ("Do nothing", "nothing", lambda: None),
            "undo-release": ("Undo the last release of card payments", "undo", lambda: sh("kubectl rollout undo deploy/payment && kubectl rollout status deploy/payment --timeout=120s")),
            "restart-checkout": ("Restart checkout", "restart", restart("checkout")),
            "two-payments": ("Run twice as many copies of card payments", "scale", scale("payment", 2)),
            "memory-checkout": ("Give checkout more memory", "limit", more_memory("checkout")),
            "restart-queue": ("Restart the order queue", "restart", restart("kafka")),
            "restart-all": ("Restart the whole shop", "restart", restart(*PARTS)),
        },
    }
