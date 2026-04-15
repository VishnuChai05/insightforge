"""Quick dependency check for Project Prism API."""
import sys
print(f"Python: {sys.version}")
print()

deps = [
    ("fastapi", "fastapi"),
    ("uvicorn", "uvicorn"),
    ("groq", "groq"),
    ("pydantic", "pydantic"),
    ("httpx", "httpx"),
    ("aiohttp", "aiohttp"),
    ("bs4", "beautifulsoup4"),
    ("sentry_sdk", "sentry-sdk"),
    ("upstash_redis", "upstash-redis"),
    ("dotenv", "python-dotenv"),
]

ok, missing = [], []
for mod, name in deps:
    try:
        m = __import__(mod)
        ver = getattr(m, "__version__", "installed")
        print(f"  OK      {name}: {ver}")
        ok.append(name)
    except ImportError:
        print(f"  MISSING {name}")
        missing.append(name)

print()
print(f"Result: {len(ok)} OK, {len(missing)} MISSING")
if missing:
    print(f"Missing packages: {', '.join(missing)}")
    sys.exit(1)
