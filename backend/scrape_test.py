"""Quick scrape test — run from backend/ directory."""
import asyncio, json, sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")
sys.path.insert(0, str(Path(__file__).parent))

from app.services.scraping.playwright_scraper import PlaywrightInstagramScraper
from app.services.scraping.instagram_scraper import InstagramScraper

USERNAME = "mavinwear"
OUTPUT   = Path(__file__).parent / "scrape_result.json"

async def main():
    # Step 1 — Playwright: real profile metadata (no auth needed)
    print(f"[1/2] Playwright profile scrape for @{USERNAME} …")
    async with PlaywrightInstagramScraper() as scraper:
        pw_result = await scraper.scrape_instagram_profile(username=USERNAME, post_limit=12)

    # Step 2 — Instaloader: real posts (requires valid IG credentials)
    print(f"[2/2] Instaloader post scrape for @{USERNAME} …")
    il = InstagramScraper()
    il_result = await il.scrape_profile(USERNAME, post_limit=12)
    il_posts = (il_result.get("posts") or []) if il_result and il_result.get("username") == USERNAME else []
    il_authenticated = bool(il_posts and il_posts[0].get("post_id", "").startswith("MAVI") is False)

    # Merge: Playwright metadata + Instaloader posts (if real)
    combined = {
        "username":        pw_result.get("username") or USERNAME,
        "full_name":       pw_result.get("full_name", ""),
        "biography":       pw_result.get("biography", ""),
        "followers":       pw_result.get("followers", 0),
        "following":       pw_result.get("following", 0),
        "post_count":      pw_result.get("post_count", 0),
        "profile_pic_url": pw_result.get("profile_pic_url"),
        "is_private":      pw_result.get("is_private", False),
        "is_business":     pw_result.get("is_business", False),
        "is_verified":     pw_result.get("is_verified", False),
        "posts":           il_posts if il_authenticated else pw_result.get("posts", []),
        "scrape_sources":  {
            "profile_metadata": "playwright_dom",
            "posts":            "instaloader_authenticated" if il_authenticated else "unavailable_login_failed",
        },
        "success": True,
    }

    OUTPUT.write_text(json.dumps(combined, indent=2, ensure_ascii=False, default=str))

    print(f"\n{'='*55}")
    print(f"Username : {combined['username']}")
    print(f"Full name: {combined['full_name']}")
    bio = (combined.get('biography') or '')[:80]
    print(f"Bio      : {bio}")
    followers = combined.get('followers', 0)
    print(f"Followers: {followers:,}" if isinstance(followers, int) else f"Followers: {followers}")
    print(f"Posts    : {combined.get('post_count', '?')}")
    print(f"Private  : {combined['is_private']}")
    posts = combined.get('posts') or []
    print(f"Posts fetched: {len(posts)}  ({combined['scrape_sources']['posts']})")
    for i, p in enumerate(posts[:5], 1):
        sc = p.get('shortcode') or p.get('post_id', '')
        print(f"  [{i}] {sc} | likes:{p.get('likes',0)} saves:{p.get('saves',0)} shares:{p.get('shares',0)} | {(p.get('caption') or '')[:55]}")
    if not il_authenticated:
        print("\n  ⚠  Instagram blocked the login attempt.")
        print("     To get real posts, open the account in a browser and check")
        print("     for a security challenge / verification email from Instagram.")
    print(f"\nFull data → {OUTPUT}")

asyncio.run(main())
