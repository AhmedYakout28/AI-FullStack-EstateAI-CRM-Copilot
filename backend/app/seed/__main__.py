from app.seed.runner import run_seed

if __name__ == "__main__":
    _result = run_seed()
    if not _result.passed:
        raise SystemExit(1)
