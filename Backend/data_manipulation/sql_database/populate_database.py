from neo4j import GraphDatabase
from pymongo import MongoClient
import psycopg2

from utils.constants import PostgresConstants, MongoDBConstants, Neo4JConstants

POSTGRES_PARAMS = {
    'dbname': 'twitter',
    'user': PostgresConstants.USER,
    'password': PostgresConstants.PASSWORD,
    'host': PostgresConstants.HOST,
    'port': PostgresConstants.PORT
}

client = MongoClient(MongoDBConstants.URL)
mongo_db = client["twitter_db"]
users_col = mongo_db['users']
network_col = mongo_db['network']
tweets_col = mongo_db['tweets']

pg_conn = psycopg2.connect(**POSTGRES_PARAMS)
pg_cursor = pg_conn.cursor()

driver = GraphDatabase.driver(Neo4JConstants.URL, auth=(Neo4JConstants.USER, Neo4JConstants.PASSWORD))


def migrate_users():
    with driver.session(database="twitter") as session:
        result = session.run("""
            MATCH (u:User)
            ORDER BY id(u)
            RETURN id(u) AS id,
                   u.username AS username,
                   u.fullname AS fullname,
                   u.password AS password
            LIMIT 10000
        """)
        for r in result:
            pg_cursor.execute("""
                INSERT INTO users (id, username, fullname, password)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (id) DO NOTHING;
            """, (r["id"], r["username"], r["fullname"], r["password"]))
    pg_conn.commit()


def migrate_followers():
    with driver.session(database="twitter") as session:
        result = session.run("""
            CALL {
              MATCH (u:User)
              ORDER BY id(u)
              LIMIT 10000
              RETURN collect(id(u)) AS ids
            }
            MATCH (f:User)-[:FOLLOWS]->(t:User)
            WHERE id(f) IN ids AND id(t) IN ids AND id(f) <> id(t) 
            RETURN id(f) AS follower_id,
                   id(t) AS followed_id

        """)
        for r in result:
            pg_cursor.execute("""
                INSERT INTO user_followers (follower_id, followed_id)
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING;
            """, (r["follower_id"], r["followed_id"]))
    pg_conn.commit()


def migrate_tweets():
    for tweet in tweets_col.find({"isRetweet": False}):
        pg_cursor.execute("""
            INSERT INTO tweets (id, user_id, text, date)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (id) DO NOTHING;
        """, (
            tweet['_id'],
            tweet.get('userid'),
            tweet.get('text'),
            tweet.get('date')
        ))
    pg_conn.commit()


def migrate_retweets():
    for tweet in tweets_col.find({"isRetweet": True}):
        pg_cursor.execute("""
            INSERT INTO retweets (user_id, tweet_id, date)
            VALUES (%s, %s, %s)
            ON CONFLICT (user_id, tweet_id) DO NOTHING;
        """, (
            tweet.get('userid'),
            tweet.get('reTweetedTweetId'),
            tweet.get('date')
        ))
    pg_conn.commit()


if __name__ == "__main__":
    try:
        # migrate_users()
        # migrate_followers()
        # migrate_tweets()
        # migrate_retweets()
        pass
    except Exception as e:
        print(e)
        pg_conn.rollback()
    finally:
        pg_cursor.close()
        pg_conn.close()
        client.close()
