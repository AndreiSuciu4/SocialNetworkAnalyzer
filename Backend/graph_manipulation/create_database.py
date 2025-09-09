import math
from datetime import datetime

from neo4j import GraphDatabase
from pymongo import MongoClient

from utils.constants import MongoDBConstants, Neo4JConstants

mongo_client = MongoClient(MongoDBConstants.URL)
mongo_db = mongo_client["twitter_db"]


def create_user_nodes(driver):
    users_collection = mongo_db["users"]

    with driver.session(database="twitter") as session:
        users = users_collection.find({}, {
            "_id": 1,
            "username": 1,
            "fullname": 1,
            "password": 1,
            "followersCount": 1,
            "friendsCount": 1
        })

        for user in users:
            session.run(
                """
                MERGE (u:User {id: $id})
                SET u.username = $username,
                    u.fullname = $fullname,
                    u.password = $password,
                    u.followersCount = $followersCount,
                    u.friendsCount = $friendsCount
                """,
                id=int(user["_id"]),
                username=user.get("username", ""),
                fullname=user.get("fullname", ""),
                password=user.get("password", ""),
                followersCount=user.get("followersCount", 0),
                friendsCount=user.get("friendsCount", 0),
            )


def create_follow_relationships(driver, batch_size=500):
    network_collection = mongo_db["network"]

    batch = []
    cursor = network_collection.find({}, {"_id": 1, "followers": 1})

    for doc in cursor:
        followed_id = doc["_id"]
        followers = doc.get("followers", [])

        for follower_id in followers:
            batch.append({
                "follower_id": int(follower_id),
                "followed_id": int(followed_id)
            })

    if not batch:
        return

    with driver.session(database="twitter") as session:
        for small_batch in chunks(batch, batch_size):
            session.run(
                """
                UNWIND $batch AS row
                MATCH (follower:User {id: row.follower_id})
                MATCH (followed:User {id: row.followed_id})
                CREATE (follower)-[:FOLLOWS]->(followed)
                """,
                batch=small_batch
            )


def create_tweet_nodes(driver):
    tweets_collection = mongo_db["tweets"]

    tweets_cursor = tweets_collection.find(
        {"isRetweet": False},
        {
            "_id": 1,
            "retweetCount": 1,
            "favCount": 1,
            "hashtags": 1,
            "urls": 1,
            "topics": 1,
            "text": 1
        },
        no_cursor_timeout=True
    ).batch_size(100)

    with driver.session(database="twitter") as session:
        try:
            for tweet in tweets_cursor:
                session.run(
                    """
                    MERGE (t:Tweet {id: $id})
                    SET t.retweetCount = $retweetCount,
                        t.favCount = $favCount,
                        t.hashtags = $hashtags,
                        t.urls = $urls,
                        t.topics = $topics,
                        t.text = $text
                    """,
                    id=int(tweet["_id"]),
                    retweetCount=tweet.get("retweetCount", 0),
                    favCount=tweet.get("favCount", 0),
                    hashtags=tweet.get("hashtags", []),
                    urls=tweet.get("urls", []),
                    topics=tweet.get("topics", []),
                    text=tweet.get("text", "")
                )
        finally:
            tweets_cursor.close()


def create_posted_relationships(driver, batch_size=5000):
    tweets_collection = mongo_db["tweets"]

    tweets = tweets_collection.find(
        {"isRetweet": False},
        {"_id": 1, "userid": 1, "date": 1}
    )

    batch = []
    for tweet in tweets:
        raw_date = tweet.get("date")

        if isinstance(raw_date, dict):
            raw_date = raw_date.get("$date")

        if isinstance(raw_date, datetime):
            date_str = raw_date.isoformat()
        else:
            date_str = str(raw_date)

        batch.append({
            "user_id": int(tweet["userid"]),
            "tweet_id": int(tweet["_id"]),
            "date": date_str
        })

    if not batch:
        return

    with driver.session(database="twitter") as session:
        for small_batch in chunks(batch, batch_size):
            session.run(
                """
                UNWIND $batch AS row
                MATCH (u:User {id: toInteger(row.user_id)})
                MATCH (t:Tweet {id: toInteger(row.tweet_id)})
                CREATE (u)-[:POSTED {date: datetime(row.date)}]->(t);
                """,
                batch=small_batch
            )


def chunks(list, n):
    for i in range(0, len(list), n):
        yield list[i:i + n]


def create_retweeted_relationships(driver, batch_size=5000):
    tweets_collection = mongo_db["tweets"]

    tweets = tweets_collection.find(
        {"isRetweet": True},
        {"userid": 1, "reTweetedTweetId": 1, "date": 1}
    )

    batch = []
    for tweet in tweets:
        raw_date = tweet.get("date")
        if isinstance(raw_date, dict):
            raw_date = raw_date.get("$date")
        if isinstance(raw_date, datetime):
            date_str = raw_date.isoformat()
        else:
            date_str = str(raw_date)

        batch.append({
            "user_id": int(tweet["userid"]),
            "original_tweet_id": int(tweet["reTweetedTweetId"]),
            "date": date_str
        })

    if not batch:
        return

    with driver.session(database="twitter") as session:
        for small_batch in chunks(batch, batch_size):
            session.run(
                """
                UNWIND $batch AS row
                MATCH (u:User {id: toInteger(row.user_id)})
                MATCH(t:Tweet {id: toInteger(row.original_tweet_id)})
                CREATE (u)-[:RETWEETED {date: datetime(row.date)}]->(t);
                """,
                batch=small_batch
            )


def mark_low_degree_users(driver, threshold=2):
    with driver.session(database="twitter") as session:
        res_mark = session.run("""
            MATCH (u:User)
            WITH u,
                 COUNT { (u)-[:FOLLOWS]->() } + COUNT { ()-[:FOLLOWS]->(u) } AS totalDegree
            WHERE totalDegree <= $th
            SET u:LowDegree,
                u.lowDegree = true
            RETURN count(u) AS marked
        """, {"th": threshold}).single()

        return res_mark["marked"]


def mark_is_hub_users(driver, percent=2):
    with driver.session(database="twitter") as session:
        row = session.run("MATCH (u:User) RETURN count(u) AS n").single()
        total_users = int(row["n"])
        k = max(1, math.ceil(total_users * (percent / 100.0)))

        res_mark = session.run("""
                MATCH (u:User)
                WITH u, COUNT { ()-[:FOLLOWS]->(u) } AS followers
                ORDER BY followers DESC, u.id ASC
                LIMIT $k
                SET u.isHub = true
                SET u:Hub
                RETURN count(u) AS marked
            """, {"k": k}).single()
        return res_mark["marked"]


def mark_is_hub_users_with_retweeted(driver, percent=2):
    with driver.session(database="twitter") as session:
        row = session.run("MATCH (u:User) RETURN count(u) AS n").single()
        total_users = int(row["n"])
        k = max(1, math.ceil(total_users * (percent / 100.0)))

        rec = session.run("""
            MATCH (u:User)
            OPTIONAL MATCH (:User)-[:FOLLOWS]->(u)
            WITH u, count(*) AS followers

            OPTIONAL MATCH (:User)-[:RETWEETED]->(:Tweet)<-[:POSTED]-(u)
            WITH u, followers, count(*) AS rt_in

            WITH u, followers, rt_in,
                 1.0 * followers + log(1 + rt_in) AS score
            ORDER BY score DESC, u.id ASC
            WITH collect({u:u, score:score})[0..$k] AS hubs

            CALL {
              MATCH (x:User) WHERE x.isHub OR x:Hub
              REMOVE x.isHub, x:Hub, x.hubScore
            }

            UNWIND hubs AS h
            WITH h.u AS u, h.score AS score
            SET u.isHub = true, u:Hub, u.hubScore = score
            RETURN count(*) AS marked
        """, {"k": k}).single()

        return 0 if not rec else rec["marked"]


if __name__ == "__main__":
    # driver = GraphDatabase.driver(Neo4JConstants.URL, auth=(Neo4JConstants.USER, Neo4JConstants.PASSWORD))

    # create_user_nodes(driver)
    # create_follow_relationships(driver)
    # create_tweet_nodes(driver)
    # create_posted_relationships(driver)
    # create_retweeted_relationships(driver)
    # marked = mark_low_degree_users(driver)
    # marked = mark_is_hub_users(driver)
    # marked = mark_is_hub_users_with_retweeted(driver)
    # print(marked)
    # driver.close()
    pass
