from pymongo import MongoClient
import csv
from itertools import cycle

from utils.constants import MongoDBConstants

client = MongoClient(MongoDBConstants.URL)
mongo_db = client["twitter_db"]


def delete_tweets_without_valid_user():
    tweets_col = mongo_db["tweets"]
    users_col = mongo_db["users"]

    valid_user_ids = set(doc["_id"] for doc in users_col.find({}, {"_id": 1}))

    tweets_col.delete_many({
        "userid": {"$nin": list(valid_user_ids)}
    })


def delete_tweets_without_valid_reTweetedUserId():
    tweets_col = mongo_db["tweets"]
    users_col = mongo_db["users"]

    valid_user_ids = set(doc["_id"] for doc in users_col.find({}, {"_id": 1}))

    tweets_col.delete_many({
        "reTweetedUserId": {
            "$exists": True,
            "$nin": list(valid_user_ids)
        }
    })


def delete_invalid_retweets():
    tweets_col = mongo_db["tweets"]

    valid_tweet_ids = set(
        doc["_id"] for doc in tweets_col.find({"isRetweet": False}, {"_id": 1})
    )

    cursor = tweets_col.find(
        {"isRetweet": True, "reTweetedTweetId": {"$exists": True}},
        {"_id": 1, "reTweetedTweetId": 1}
    )

    for doc in cursor:
        retweeted_id = doc.get("reTweetedTweetId")
        if retweeted_id not in valid_tweet_ids:
            tweets_col.delete_one({"_id": doc["_id"]})


def delete_unreferenced_original_tweets():
    tweets_col = mongo_db["tweets"]

    referenced_ids = set(
        doc["reTweetedTweetId"]
        for doc in tweets_col.find(
            {"reTweetedTweetId": {"$exists": True}},
            {"reTweetedTweetId": 1}
        )
    )

    tweets_col.delete_many({
        "isRetweet": False,
        "_id": {"$nin": list(referenced_ids)}
    })


def fill_text_for_original_tweets(csv_file_path):
    tweets_col = mongo_db["tweets"]

    texts = []
    with open(csv_file_path, newline='', encoding='ISO-8859-1') as csvfile:
        reader = csv.reader(csvfile, delimiter=',', quotechar='"')
        for row in reader:
            if len(row) >= 6:
                texts.append(row[5])

    text_iterator = cycle(texts)

    query = {
        "isRetweet": False,
        "text": {"$exists": False}
    }

    cursor = tweets_col.find(query, no_cursor_timeout=True)

    for tweet in cursor:
        tweet_text = next(text_iterator)

        tweets_col.update_one(
            {"_id": tweet["_id"]},
            {"$set": {"text": tweet_text}}
        )


def remove_retweet_duplicates():
    tweets_collection = mongo_db["tweets"]

    seen = set()
    to_delete = []

    cursor = tweets_collection.find(
        {"isRetweet": True},
        {
            "_id": 1,
            "userid": 1,
            "reTweetedTweetId": 1
        }
    )

    for doc in cursor:
        key = (doc.get("userid"), doc.get("reTweetedTweetId"))
        if key in seen:
            to_delete.append(doc["_id"])
        else:
            seen.add(key)

    if to_delete:
        tweets_collection.delete_many({"_id": {"$in": to_delete}})


if __name__ == "__main__":
    # delete_tweets_without_valid_user()
    # delete_tweets_without_valid_reTweetedUserId()
    # delete_invalid_retweets()
    # delete_unreferenced_original_tweets()
    # fill_text_for_original_tweets("../data/training.1600000.processed.noemoticon.csv")
    # remove_retweet_duplicates()
    pass
