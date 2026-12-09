"""Topics the user can follow, and the RSS feeds that feed each one.

Add or swap feeds freely: every topic just needs a label, an emoji and a list of RSS/Atom URLs.
"""

TOPICS: dict[str, dict] = {
    "world": {
        "label": "World",
        "emoji": "🌍",
        "feeds": [
            "https://feeds.bbci.co.uk/news/world/rss.xml",
            "https://www.aljazeera.com/xml/rss/all.xml",
            "https://rss.nytimes.com/services/xml/rss/nyt/World.xml",
        ],
    },
    "india": {
        "label": "India",
        "emoji": "🇮🇳",
        "feeds": [
            "https://www.thehindu.com/news/national/feeder/default.rss",
            "https://timesofindia.indiatimes.com/rssfeeds/-2128936835.cms",
            "https://feeds.bbci.co.uk/news/world/asia/india/rss.xml",
        ],
    },
    "technology": {
        "label": "Technology",
        "emoji": "💻",
        "feeds": [
            "https://feeds.bbci.co.uk/news/technology/rss.xml",
            "https://www.theverge.com/rss/index.xml",
            "https://techcrunch.com/feed/",
            "https://feeds.arstechnica.com/arstechnica/index",
        ],
    },
    "ai": {
        "label": "AI",
        "emoji": "🤖",
        "feeds": [
            "https://venturebeat.com/category/ai/feed/",
            "https://www.technologyreview.com/topic/artificial-intelligence/feed",
            "https://techcrunch.com/category/artificial-intelligence/feed/",
        ],
    },
    "business": {
        "label": "Business",
        "emoji": "📈",
        "feeds": [
            "https://feeds.bbci.co.uk/news/business/rss.xml",
            "https://www.cnbc.com/id/10001147/device/rss/rss.html",
            "https://economictimes.indiatimes.com/rssfeedstopstories.cms",
        ],
    },
    "markets": {
        "label": "Markets",
        "emoji": "💹",
        "feeds": [
            "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
            "https://www.cnbc.com/id/10000664/device/rss/rss.html",
        ],
    },
    "science": {
        "label": "Science",
        "emoji": "🔬",
        "feeds": [
            "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml",
            "https://www.sciencedaily.com/rss/top/science.xml",
        ],
    },
    "space": {
        "label": "Space",
        "emoji": "🚀",
        "feeds": [
            "https://www.nasa.gov/rss/dyn/breaking_news.rss",
            "https://www.space.com/feeds/all",
        ],
    },
    "health": {
        "label": "Health",
        "emoji": "🩺",
        "feeds": [
            "https://feeds.bbci.co.uk/news/health/rss.xml",
            "https://www.sciencedaily.com/rss/health_medicine.xml",
        ],
    },
    "sports": {
        "label": "Sports",
        "emoji": "🏏",
        "feeds": [
            "https://feeds.bbci.co.uk/sport/rss.xml",
            "https://www.espn.com/espn/rss/news",
        ],
    },
    "entertainment": {
        "label": "Entertainment",
        "emoji": "🎬",
        "feeds": [
            "https://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml",
            "https://variety.com/feed/",
        ],
    },
    "politics": {
        "label": "Politics",
        "emoji": "🏛️",
        "feeds": [
            "https://feeds.bbci.co.uk/news/politics/rss.xml",
            "https://rss.nytimes.com/services/xml/rss/nyt/Politics.xml",
        ],
    },
}
