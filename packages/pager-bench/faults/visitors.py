"""Turns the shop's own visitors (locustfile.py, release 3.2.0) into ours: a seed, and nobody asks the AI helper, which we don't run."""
import sys
from patch import once


text = sys.stdin.read()
text = once(text, "import random\n", "import random\nimport seed\n")
text = once(text, "    @task(3)\n    def ask_agent(self):", "    def ask_agent(self):")
sys.stdout.write(text)
