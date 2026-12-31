# The investigator

The investigating is done by [HolmesGPT](https://github.com/HolmesGPT/holmesgpt) 0.50.0 (Apache-2.0, a CNCF sandbox project), used as a library exactly as it is released: its prompt, its loop, its tools.
A test compares every one of its files with the fingerprints it was published with.

What is ours is the gate around it (`pager_holmes/wrap.py`): every answer a tool gives passes our code before the model reads it, is written down as it came, and nothing starts if one tool is left out of the gate.
It gets four sources to read from (metrics, logs, traces, the cluster) and none that can write, run commands or reach the internet.

    uv venv .venv --python 3.12 && uv pip install --require-hashes -r requirements.txt
    python -m pytest tests
    python -m pager_holmes.investigate WHERE.json ALERT.txt OUT_DIR --model MODEL --api-base URL
