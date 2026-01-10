#!/usr/bin/env python3
"""Scrape Reddit e-commerce and AI automation discussions."""

import requests
import json
import time
from datetime import datetime

SUBREDDITS = ["ecommerce", "shopify", "Entrepreneur"]
SEARCH_QUERIES = ["AI automation", "AI tools business", "AI ecommerce", "AI B2B"]
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) DocETL Research Bot"

def fetch_subreddit_posts(subreddit, limit=100, sort="top", time_filter="year"):
    """Fetch posts from a subreddit."""
    url = f"https://www.reddit.com/r/{subreddit}/{sort}.json"
    params = {"limit": limit, "t": time_filter}
    headers = {"User-Agent": USER_AGENT}

    posts = []
    after = None

    while len(posts) < limit:
        if after:
            params["after"] = after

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
                    "source": f"r/{subreddit}"
                })

            after = data["data"].get("after")
            if not after:
                break

            time.sleep(1)  # Rate limiting

        except Exception as e:
            print(f"Error fetching r/{subreddit}: {e}")
            break

    return posts[:limit]


def search_reddit(query, limit=50):
    """Search Reddit for specific terms."""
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
                "source": f"search:{query}"
            })

    except Exception as e:
        print(f"Error searching for '{query}': {e}")

    return posts


def main():
    all_posts = []
    seen_ids = set()

    # Fetch from each subreddit
    for subreddit in SUBREDDITS:
        print(f"Fetching r/{subreddit}...")
        posts = fetch_subreddit_posts(subreddit, limit=100)
        for post in posts:
            if post["id"] not in seen_ids:
                all_posts.append(post)
                seen_ids.add(post["id"])
        print(f"  Got {len(posts)} posts")
        time.sleep(2)

    # Search for AI-related content
    for query in SEARCH_QUERIES:
        print(f"Searching: {query}...")
        posts = search_reddit(query, limit=50)
        for post in posts:
            if post["id"] not in seen_ids:
                all_posts.append(post)
                seen_ids.add(post["id"])
        print(f"  Got {len(posts)} posts")
        time.sleep(2)

    # Save to JSON
    output_file = "reddit_ecommerce_data.json"
    with open(output_file, "w") as f:
        json.dump(all_posts, f, indent=2)

    print(f"\nTotal unique posts: {len(all_posts)}")
    print(f"Saved to {output_file}")

    # Print summary
    subreddit_counts = {}
    for post in all_posts:
        sr = post["subreddit"]
        subreddit_counts[sr] = subreddit_counts.get(sr, 0) + 1

    print("\nPosts by subreddit:")
    for sr, count in sorted(subreddit_counts.items(), key=lambda x: -x[1])[:10]:
        print(f"  r/{sr}: {count}")


if __name__ == "__main__":
    main()
