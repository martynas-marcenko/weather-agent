#!/usr/bin/env python3
"""Scrape r/ShopifyeCommerce comprehensively."""

import requests
import json
import time
from datetime import datetime

SUBREDDIT = "ShopifyeCommerce"
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) DocETL Research Bot"

def fetch_posts(after=None, sort="new"):
    """Fetch posts with pagination."""
    url = f"https://www.reddit.com/r/{SUBREDDIT}/{sort}.json"
    params = {"limit": 100}
    if after:
        params["after"] = after
    
    headers = {"User-Agent": USER_AGENT}
    
    try:
        response = requests.get(url, params=params, headers=headers, timeout=15)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"  Error: {e}")
        return None

def main():
    all_posts = []
    seen_ids = set()
    after = None
    page = 0
    
    print(f"Scraping r/{SUBREDDIT}...")
    print("-" * 50)
    
    # Scrape using "new" sort (goes back furthest)
    while True:
        page += 1
        print(f"Page {page}: fetching...", end=" ")
        
        data = fetch_posts(after=after, sort="new")
        if not data or "data" not in data:
            print("No data returned, stopping.")
            break
        
        posts = data["data"]["children"]
        if not posts:
            print("No more posts.")
            break
        
        new_count = 0
        for child in posts:
            post = child["data"]
            if post["id"] not in seen_ids:
                all_posts.append({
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
                new_count += 1
        
        oldest_date = datetime.fromtimestamp(posts[-1]["data"]["created_utc"]).strftime("%Y-%m-%d")
        print(f"got {new_count} new posts (total: {len(all_posts)}, oldest: {oldest_date})")
        
        after = data["data"].get("after")
        if not after:
            print("No more pages (after is None).")
            break
        
        time.sleep(1.5)  # Rate limiting
    
    # Also try "top" of all time to catch popular posts we might have missed
    print("\nAlso fetching top posts of all time...")
    for time_filter in ["all", "year"]:
        after = None
        for _ in range(5):  # Get top 500 from each
            url = f"https://www.reddit.com/r/{SUBREDDIT}/top.json"
            params = {"limit": 100, "t": time_filter}
            if after:
                params["after"] = after
            
            try:
                response = requests.get(url, params=params, headers={"User-Agent": USER_AGENT}, timeout=15)
                data = response.json()
                
                for child in data["data"]["children"]:
                    post = child["data"]
                    if post["id"] not in seen_ids:
                        all_posts.append({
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
            except:
                break
    
    # Sort by date
    all_posts.sort(key=lambda x: x["created_utc"], reverse=True)
    
    # Save
    output_file = "shopify_ecommerce_full.json"
    with open(output_file, "w") as f:
        json.dump(all_posts, f, indent=2)
    
    print("\n" + "=" * 50)
    print(f"Total posts scraped: {len(all_posts)}")
    print(f"Saved to: {output_file}")
    
    # Date range
    if all_posts:
        newest = all_posts[0]["created_date"]
        oldest = all_posts[-1]["created_date"]
        print(f"Date range: {oldest} to {newest}")
    
    # Stats
    print(f"\nPosts by year:")
    years = {}
    for p in all_posts:
        year = p["created_date"][:4]
        years[year] = years.get(year, 0) + 1
    for year in sorted(years.keys(), reverse=True):
        print(f"  {year}: {years[year]} posts")

if __name__ == "__main__":
    main()
