"""
Runnable entry point kept for backwards compatibility (#36).

The example itself lives in examples/basic.py; this shim delegates
to its main() so existing ``python run_code.py`` invocations keep
working with byte-identical stdout (pinned by
test/test_run_code_smoke.py).
"""
from examples.basic import main

if __name__ == "__main__":
    main()
