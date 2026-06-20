import asyncio
import os
from dotenv import load_dotenv

load_dotenv()

from core.types import SearchResult
from providers.brave import BraveProvider
from providers.searxng import SearxngProvider

async def test_brave():
    print("--- Testing Brave ---")
    provider = BraveProvider()
    try:
        results = await provider.search("Apple", max_results=2, language="zh-cn")
        print(f"Brave returned {len(results)} results.")
        for r in results:
            print(r.title, r.url)
    except Exception as e:
        print("Brave Error:", e)
    finally:
        await provider.close()

async def test_searxng():
    print("--- Testing SearXNG ---")
    provider = SearxngProvider()
    try:
        results = await provider.search("Apple", max_results=2)
        print(f"SearXNG returned {len(results)} results.")
        for r in results:
            print(r.title, r.url)
    except Exception as e:
        print("SearXNG Error:", e)
    finally:
        await provider.close()

async def main():
    await test_brave()
    await test_searxng()

asyncio.run(main())
