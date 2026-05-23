"""
Run this ONCE to save your Instagram session for the scraper.
A real browser window will open — log in normally, then press Enter here.

Usage:
    python3 save_ig_session.py

Output: ig_state.json  (kept in backend/ — never commit this file)
"""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

OUTPUT = Path(__file__).parent / "ig_state.json"

async def main():
    print("Opening browser — log in to Instagram normally, then come back here.")
    print("(Complete any 2FA / verification steps too)\n")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, slow_mo=50)
        ctx = await browser.new_context()
        page = await ctx.new_page()
        await page.goto("https://www.instagram.com/accounts/login/")

        print("Waiting for you to log in …")
        print("(Press ENTER here once you see your Instagram feed)\n")
        await asyncio.get_event_loop().run_in_executor(None, input)

        await ctx.storage_state(path=str(OUTPUT))
        await browser.close()

    print(f"Session saved → {OUTPUT}")
    print("\nNow add this to backend/.env:")
    print(f"  INSTAGRAM_STORAGE_STATE_PATH={OUTPUT}")

asyncio.run(main())
