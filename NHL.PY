
import streamlit as st
import requests
from datetime import datetime, timedelta, timezone

# YouTube API Key
# Add your key to Streamlit Secrets
API_KEY = st.secrets["AIzaSyAjNdONzc1zIwxblEvKxfQXfD68XsIVQeQ"]

YOUTUBE_SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"
YOUTUBE_VIDEO_URL = "https://www.googleapis.com/youtube/v3/videos"
YOUTUBE_CHANNEL_URL = "https://www.googleapis.com/youtube/v3/channels"

# Streamlit App Title
st.set_page_config(page_title="NHL Viral Topics Tool", layout="wide")
st.title("🏒 YouTube NHL Viral Topics Tool")
st.write("Discover trending NHL videos from smaller channels.")

# Input Fields
days = st.number_input(
    "Enter Days to Search (1-30):",
    min_value=1,
    max_value=30,
    value=5
)

max_subscribers = st.number_input(
    "Maximum Channel Subscribers:",
    min_value=100,
    value=3000
)

# NHL Keywords
keywords = [
    "NHL News",
    "NHL Trade Rumors",
    "NHL Highlights",
    "NHL Breaking News",
    "NHL Controversy",
    "NHL Drama",
    "NHL Players",
    "NHL Best Moments",
    "NHL Unexpected Moments",
    "NHL Rivalries",
    "NHL Stanley Cup",
    "NHL Playoffs",
    "NHL Goalie",
    "NHL Coach",
    "NHL History",
    "NHL Biggest Mistakes",
    "NHL Worst Decisions",
    "NHL Player Stories",
    "NHL Career Ending Moments",
    "NHL Insane Moments"
]

# Fetch Data Button
if st.button("Fetch NHL Viral Topics"):

    try:
        start_date = (
            datetime.now(timezone.utc) - timedelta(days=int(days))
        ).isoformat(timespec="seconds").replace("+00:00", "Z")

        all_results = []
        seen_videos = set()

        for keyword in keywords:

            st.write(f"🔍 Searching: {keyword}")

            search_params = {
                "part": "snippet",
                "q": keyword,
                "type": "video",
                "order": "viewCount",
                "publishedAfter": start_date,
                "maxResults": 5,
                "key": API_KEY
            }

            response = requests.get(
                YOUTUBE_SEARCH_URL,
                params=search_params,
                timeout=30
            )
            response.raise_for_status()
            data = response.json()

            if "items" not in data or not data["items"]:
                continue

            videos = data["items"]

            video_ids = [
                v["id"]["videoId"]
                for v in videos
                if v.get("id", {}).get("videoId")
            ]

            if not video_ids:
                continue

            # Fetch video statistics
            stats_params = {
                "part": "statistics,snippet",
                "id": ",".join(video_ids),
                "key": API_KEY
            }

            stats_response = requests.get(
                YOUTUBE_VIDEO_URL,
                params=stats_params,
                timeout=30
            )
            stats_response.raise_for_status()

            stats_data = stats_response.json()

            if not stats_data.get("items"):
                continue

            # Map video statistics by video ID
            stats_map = {
                item["id"]: item
                for item in stats_data["items"]
            }

            channel_ids = list(set(
                item["snippet"]["channelId"]
                for item in stats_data["items"]
            ))

            # Fetch channel statistics
            channel_params = {
                "part": "statistics",
                "id": ",".join(channel_ids),
                "key": API_KEY
            }

            channel_response = requests.get(
                YOUTUBE_CHANNEL_URL,
                params=channel_params,
                timeout=30
            )
            channel_response.raise_for_status()

            channel_data = channel_response.json()

            channels_map = {
                channel["id"]: channel
                for channel in channel_data.get("items", [])
            }

            # Collect Results
            for video in stats_data["items"]:

                video_id = video["id"]

                if video_id in seen_videos:
                    continue

                seen_videos.add(video_id)

                snippet = video["snippet"]
                statistics = video.get("statistics", {})

                channel_id = snippet["channelId"]
                channel = channels_map.get(channel_id)

                if not channel:
                    continue

                channel_stats = channel.get("statistics", {})

                # Skip hidden subscriber counts
                if channel_stats.get("hiddenSubscriberCount"):
                    continue

                views = int(statistics.get("viewCount", 0))
                subs = int(channel_stats.get("subscriberCount", 0))

                if subs < max_subscribers:

                    all_results.append({
                        "Keyword": keyword,
                        "Title": snippet.get("title", "N/A"),
                        "Channel": snippet.get("channelTitle", "N/A"),
                        "Description": snippet.get("description", "")[:200],
                        "URL": f"https://www.youtube.com/watch?v={video_id}",
                        "Views": views,
                        "Subscribers": subs,
                        "Published": snippet.get("publishedAt", "")
                    })

        # Sort by views
        all_results.sort(
            key=lambda x: x["Views"],
            reverse=True
        )

        # Display Results
        if all_results:

            st.success(
                f"Found {len(all_results)} unique videos!"
            )

            for result in all_results:

                with st.container():

                    st.subheader(result["Title"])

                    st.write(
                        f"**Keyword:** {result['Keyword']}"
                    )

                    st.write(
                        f"**Channel:** {result['Channel']}"
                    )

                    st.write(
                        f"**Description:** {result['Description']}"
                    )

                    st.markdown(
                        f"**URL:** [Watch Video]({result['URL']})"
                    )

                    col1, col2 = st.columns(2)

                    col1.metric("Views", f"{result['Views']:,}")
                    col2.metric(
                        "Subscribers",
                        f"{result['Subscribers']:,}"
                    )

                    st.write(
                        f"**Published:** {result['Published']}"
                    )

                    st.divider()

        else:

            st.warning(
                "No results found for channels below "
                f"{max_subscribers:,} subscribers."
            )

    except requests.exceptions.RequestException as e:
        st.error(f"YouTube API request failed: {e}")

    except Exception as e:
        st.error(f"An error occurred: {e}")
