#!/usr/bin/env python3
"""Scrape r/ShopifyeCommerce using date-range searches to get ALL posts."""

import requests
import json
import time
from datetime import datetime, timedelta

SUBREDDIT = "ShopifyeCommerce"
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) DocETL Research Bot"

def search_by_date_range(start_ts, end_ts, after=None):
    """Search posts within a timestamp range using CloudSearch syntax."""
    url = f"https://www.reddit.com/r/{SUBREDDIT}/search.json"
    
    # Reddit search with timestamp
    query = f"timestamp:{int(start_ts)}..{int(end_ts)}"
    
    params = {
        "q": query,
        "restrict_sr": "on",
        "sort": "new",
        "limit": 100,
        "syntax": "cloudsearch"
    }
    if after:
        params["after"] = after
    
    headers = {"User-Agent": USER_AGENT}
    
    try:
        response = requests.get(url, params=params, headers=headers, timeout=15)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"  Search error: {e}")
        return None

def fetch_all_from_period(start_date, end_date, seen_ids):
    """Fetch all posts from a specific period."""
    start_ts = start_date.timestamp()
    end_ts = end_date.timestamp()
    
    posts = []
    after = None
    
    while True:
        data = search_by_date_range(start_ts, end_ts, after)
        if not data or "data" not in data:
            break
        
        children = data["data"]["children"]
        if not children:
            break
        
        for child in children:
            post = child["data"]
            if post["id"] not in seen_ids:
                posts.append({
                    "id": post["id"],
                    "subreddit": SUBREDDIT,
                    "title": post["title"],
                    "selftext": post.get("selftext", ""),
                    "score": post["score"],
                    "num_comments": post["num_comments"],
                    "created_utc": post["created_utc"],
                    "created_date": datetime.fromtimestamp(post["created_utc"]).strftime("%Y-%m-%d"),
                    "author": post.get("author", "[deleted]"),
                    "url": f"https://reddit.com{post['permalink']}",
                    "upvote_ratio": post.get("upvote_ratio", 0),
                })
                seen_ids.add(post["id"])
        
        after = data["data"].get("after")
        if not after:
            break
        
        time.sleep(1)
    
    return posts

def main():
    all_posts = []
    seen_ids = set()
    
    # Load existing data if we have it
    try:
        with open("shopify_ecommerce_full.json") as f:
            existing = json.load(f)
            for p in existing:
                if p["id"] not in seen_ids:
                    all_posts.append(p)
                    seen_ids.add(p["id"])
            print(f"Loaded {len(all_posts)} existing posts")
    except:
        pass
    
    print(f"\nScraping r/{SUBREDDIT} by month...")
    print("-" * 50)
    
    # Go back 2 years, month by month
    end_date = datetime.now()
    
    for months_ago in range(24):  # 2 years
        period_end = end_date - timedelta(days=30 * months_ago)
        period_start = period_end - timedelta(days=30)
        
        period_label = period_start.strftime("%Y-%m")
        print(f"{period_label}: ", end="", flush=True)
        
        new_posts = fetch_all_from_period(period_start, period_end, seen_ids)
        all_posts.extend(new_posts)
        
        print(f"{len(new_posts)} posts (total: {len(all_posts)})")
        
        time.sleep(1.5)
    
    # Sort by date
    all_posts.sort(key=lambda x: x["created_utc"], reverse=True)
    
    # Save
    output_file = "shopify_ecommerce_full.json"
    with open(output_file, "w") as f:
        json.dump(all_posts, f, indent=2)
    
    print("\n" + "=" * 50)
    print(f"Total posts: {len(all_posts)}")
    print(f"Saved to: {output_file}")
    
    if all_posts:
        newest = all_posts[0]["created_date"]
        oldest = all_posts[-1]["created_date"]
        print(f"Date range: {oldest} to {newest}")
    
    print(f"\nPosts by year:")
    years = {}
    for p in all_posts:
        year = p["created_date"][:4]
        years[year] = years.get(year, 0) + 1
    for year in sorted(years.keys(), reverse=True):
        print(f"  {year}: {years[year]} posts")

if __name__ == "__main__":
    main()
