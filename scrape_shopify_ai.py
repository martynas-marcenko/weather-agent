#!/usr/bin/env python3
"""Scrape Reddit for Shopify AI/personalization app opportunities."""

import requests
import json
import time
from datetime import datetime

SEARCH_QUERIES = [
    "shopify AI app",
    "shopify product recommendation",
    "shopify personalization",
    "shopify product configurator",
    "shopify automation app",
    "shopify AI agent",
    "shopify upsell app",
    "shopify cross sell",
    "shopify custom product",
    "shopify quiz recommendation",
    "site:reddit.com shopify recommendation engine",
    "site:reddit.com shopify personalized",
]

SUBREDDITS = ["shopify", "shopifyappstore", "ecommerce"]

USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) DocETL Research Bot"

def fetch_subreddit_posts(subreddit, query=None, limit=100, sort="relevance"):
    """Fetch posts from a subreddit with optional search."""
    if query:
        url = f"https://www.reddit.com/r/{subreddit}/search.json"
        params = {"q": query, "restrict_sr": "on", "limit": limit, "sort": sort, "t": "year"}
    else:
        url = f"https://www.reddit.com/r/{subreddit}/top.json"
        params = {"limit": limit, "t": "year"}
    
    headers = {"User-Agent": USER_AGENT}
    posts = []

    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()

        for child in data["data"]["children"]:
            post = child["data"]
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
                "search_query": query or f"r/{subreddit}/top"
            })
    except Exception as e:
        print(f"  Error: {e}")

    return posts


def search_reddit(query, limit=100):
    """Search all of Reddit."""
    url = "https://www.reddit.com/search.json"
    params = {"q": query, "limit": limit, "sort": "relevance", "t": "year"}
    headers = {"User-Agent": USER_AGENT}
    posts = []

    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()

        for child in data["data"]["children"]:
            post = child["data"]
            posts.append({
                "id": post["id"],
                "subreddit": post["subreddit"],
                "title": post["title"],
                "selftext": post.get("selftext", ""),
                "score": post["score"],
                "num_comments": post["num_comments"],
                "created_utc": post["created_utc"],
                "created_date": datetime.fromtimestamp(post["created_utc"]).strftime("%Y-%m-%d"),
                "author": post.get("author", "[deleted]"),
                "url": f"https://reddit.com{post['permalink']}",
                "upvote_ratio": post.get("upvote_ratio", 0),
                "search_query": query
            })
    except Exception as e:
        print(f"  Error searching '{query}': {e}")

    return posts


def main():
    all_posts = []
    seen_ids = set()

    # Search within Shopify subreddits
    shopify_keywords = ["AI", "recommendation", "personalization", "configurator", "automation", "upsell", "quiz"]
    for subreddit in SUBREDDITS:
        for keyword in shopify_keywords:
            print(f"Searching r/{subreddit} for '{keyword}'...")
            posts = fetch_subreddit_posts(subreddit, query=keyword, limit=50)
            for post in posts:
                if post["id"] not in seen_ids:
                    all_posts.append(post)
                    seen_ids.add(post["id"])
            print(f"  Found {len(posts)} posts ({len(all_posts)} total unique)")
            time.sleep(1)

    # Global Reddit searches
    for query in SEARCH_QUERIES:
        print(f"Searching Reddit: {query}...")
        posts = search_reddit(query, limit=50)
        for post in posts:
            if post["id"] not in seen_ids:
                all_posts.append(post)
                seen_ids.add(post["id"])
        print(f"  Found {len(posts)} posts ({len(all_posts)} total unique)")
        time.sleep(1)

    # Save
    output_file = "shopify_ai_data.json"
    with open(output_file, "w") as f:
        json.dump(all_posts, f, indent=2)

    print(f"\n{'='*50}")
    print(f"Total unique posts: {len(all_posts)}")
    print(f"Saved to {output_file}")

    # Summary
    subreddit_counts = {}
    for post in all_posts:
        sr = post["subreddit"]
        subreddit_counts[sr] = subreddit_counts.get(sr, 0) + 1

    print("\nTop subreddits:")
    for sr, count in sorted(subreddit_counts.items(), key=lambda x: -x[1])[:15]:
        print(f"  r/{sr}: {count}")


if __name__ == "__main__":
    main()
