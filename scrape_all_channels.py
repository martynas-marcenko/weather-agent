#!/usr/bin/env python3
"""Scrape multiple subreddits comprehensively."""

import requests
import json
import time
from datetime import datetime

SUBREDDITS = [
    "shopify",
    "automation",
    "AI_Agents",
    "AiForSmallBusiness",
    "n8n",  # Popular automation tool
    "zapier",  # Automation
]

USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) DocETL Research Bot"

def fetch_posts(subreddit, after=None, sort="new"):
    """Fetch posts with pagination."""
    url = f"https://www.reddit.com/r/{subreddit}/{sort}.json"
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

def scrape_subreddit(subreddit, seen_ids):
    """Scrape a subreddit as much as possible."""
    posts = []
    after = None
    page = 0
    
    # First, scrape using "new" sort
    while True:
        page += 1
        data = fetch_posts(subreddit, after=after, sort="new")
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
                    "subreddit": subreddit,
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
        
        # Progress indicator
        if page % 5 == 0:
            print(f"    Page {page}: {len(posts)} posts so far...")
    
    # Also get top posts
    for time_filter in ["all", "year", "month"]:
        after = None
        for _ in range(10):  # Up to 1000 top posts
            url = f"https://www.reddit.com/r/{subreddit}/top.json"
            params = {"limit": 100, "t": time_filter}
            if after:
                params["after"] = after
            
            try:
                response = requests.get(url, params=params, headers={"User-Agent": USER_AGENT}, timeout=15)
                if response.status_code != 200:
                    break
                data = response.json()
                
                for child in data["data"]["children"]:
                    post = child["data"]
                    if post["id"] not in seen_ids:
                        posts.append({
                            "id": post["id"],
                            "subreddit": subreddit,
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
                time.sleep(0.8)
            except:
                break
    
    return posts

def main():
    all_posts = []
    seen_ids = set()
    
    # Load existing ShopifyeCommerce data
    try:
        with open("shopify_ecommerce_full.json") as f:
            existing = json.load(f)
            for p in existing:
                if p["id"] not in seen_ids:
                    all_posts.append(p)
                    seen_ids.add(p["id"])
            print(f"Loaded {len(existing)} existing posts from ShopifyeCommerce")
    except:
        pass
    
    print("\n" + "=" * 60)
    print("SCRAPING MULTIPLE SUBREDDITS")
    print("=" * 60)
    
    for subreddit in SUBREDDITS:
        print(f"\n>>> r/{subreddit}")
        
        # Check if subreddit exists
        try:
            response = requests.get(
                f"https://www.reddit.com/r/{subreddit}/about.json",
                headers={"User-Agent": USER_AGENT},
                timeout=10
            )
            if response.status_code != 200:
                print(f"    Subreddit not accessible, skipping...")
                continue
            info = response.json()["data"]
            print(f"    Subscribers: {info.get('subscribers', 'N/A'):,}")
        except Exception as e:
            print(f"    Error checking subreddit: {e}")
            continue
        
        posts = scrape_subreddit(subreddit, seen_ids)
        all_posts.extend(posts)
        print(f"    Scraped: {len(posts)} posts (Total: {len(all_posts)})")
        
        time.sleep(2)  # Be nice between subreddits
    
    # Sort by date
    all_posts.sort(key=lambda x: x["created_utc"], reverse=True)
    
    # Save combined data
    output_file = "combined_reddit_data.json"
    with open(output_file, "w") as f:
        json.dump(all_posts, f, indent=2)
    
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Total posts: {len(all_posts)}")
    print(f"Saved to: {output_file}")
    
    if all_posts:
        newest = all_posts[0]["created_date"]
        oldest = all_posts[-1]["created_date"]
        print(f"Date range: {oldest} to {newest}")
    
    print(f"\nPosts by subreddit:")
    subs = {}
    for p in all_posts:
        subs[p["subreddit"]] = subs.get(p["subreddit"], 0) + 1
    for sub in sorted(subs.keys(), key=lambda x: subs[x], reverse=True):
        print(f"  r/{sub}: {subs[sub]:,} posts")
    
    print(f"\nPosts by year:")
    years = {}
    for p in all_posts:
        year = p["created_date"][:4]
        years[year] = years.get(year, 0) + 1
    for year in sorted(years.keys(), reverse=True):
        print(f"  {year}: {years[year]:,} posts")

if __name__ == "__main__":
    main()
