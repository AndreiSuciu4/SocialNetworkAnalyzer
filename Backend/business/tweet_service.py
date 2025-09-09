from datetime import datetime
import re

from model.post import Post
from model.repost import Repost
from model.user import User


class TweetService:
    def __init__(self, tweet_repository, tweet_generator):
        self.__tweet_repository = tweet_repository
        self.__tweet_generator = tweet_generator

    def add_tweet(self, user_id, text):
        hashtags = self.__extract_hashtags(text)
        return self.__tweet_repository.add_tweet(user_id, text, hashtags,
                                                 datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S'))

    def generate_tweet_content(self, text):
        return self.__tweet_generator.generate_tweet_content(text)

    def delete_tweet(self, user_id, tweet_id):
        self.__tweet_repository.delete_tweet(user_id, tweet_id)

    def create_retweet(self, user_id, tweet_id):
        return self.__tweet_repository.add_retweet(user_id, tweet_id, datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S'))

    def delete_retweet(self, user_id, tweet_id):
        return self.__tweet_repository.delete_retweet(user_id, tweet_id)

    def get_tweets_by_user_id(self, user_id):
        tweets = self.__tweet_repository.get_tweets_by_user_id(user_id)

        return TweetService.__map_tweets_to_non_retweeted_post(tweets)

    def get_retweets_by_user_id(self, user_id):
        tweets = self.__tweet_repository.get_retweets_by_user_id(user_id)

        return TweetService.__map_tweets_to_repost(tweets)

    def get_hashtags_recommendation(self, user_id, top_k):

        community_hashtags = self.__tweet_repository.get_top_hashtags_in_community(user_id, top_k)
        if community_hashtags is None or len(community_hashtags) == 0:
            return self.__tweet_repository.get_top_hashtags_global(top_k)

        if len(community_hashtags) == top_k:
            return community_hashtags

        global_hashtags = self.__tweet_repository.get_top_hashtags_global(top_k - len(community_hashtags))

        return community_hashtags + global_hashtags

    def search_tweet(self, user_id, query):
        k = 5
        tweets_community = self.__tweet_repository.search_tweets_by_text_in_community(user_id, query, k)
        if len(tweets_community) == k:
            return TweetService.__map_tweets_to_post(tweets_community)

        tweets_global = self.__tweet_repository.search_tweets_by_text_global(user_id, query, k - len(tweets_community))
        return TweetService.__map_tweets_to_post(tweets_community) + TweetService.__map_tweets_to_post(tweets_global)

    def recommend_tweets_in_community(self, user_id, limit, offset):
        tweets_community = self.__tweet_repository.recommend_tweets_in_community(user_id, limit, offset)
        return TweetService.__map_tweets_to_post(tweets_community)

    def recommend_tweets_global(self, user_id, limit, offset):
        tweets_global = self.__tweet_repository.recommend_tweets_global(user_id, limit, offset)
        return TweetService.__map_tweets_to_post(tweets_global)

    @staticmethod
    def __extract_hashtags(text):
        hashtags = re.findall(r"#\w+", text)
        return [tag[1:] for tag in hashtags]

    @staticmethod
    def __format_node(n, index):
        if not n:
            return None

        label = next(iter(n.labels), "Node")
        return {
            "key": str(n.id),
            "label": n.get("username") or n.get("content") or label,
            "size": 10 if label == "User" else 1,
            "color": "#6699ff" if label == "User" else "#ffcc00"
        }

    @staticmethod
    def __format_edge(rel):
        if rel is None:
            return None
        return {
            "key": str(rel.id),
            "source": str(rel.start_node.id),
            "target": str(rel.end_node.id),
            "label": rel.type
        }

    @staticmethod
    def __map_tweets_to_post(tweets):
        return [Post(tweet.get("tweet").get("id"),
              User(
                  id=tweet.get("author").get("id"),
                  username=tweet.get("author").get("username"),
                  fullname=tweet.get("author").get("fullname")
              ),
              tweet.get("tweet").get("text"),
              tweet.get("date"),
              tweet.get("retweeted")
              ).to_dict()
        for tweet in tweets]

    @staticmethod
    def __map_tweets_to_non_retweeted_post(tweets):
        return [Post(tweet.get("tweet").get("id"),
                     User(
                         id=tweet.get("author").get("id"),
                         username=tweet.get("author").get("username"),
                         fullname=tweet.get("author").get("fullname")
                     ),
                     tweet.get("tweet").get("text"),
                     tweet.get("date"),
                     False
                     ).to_dict()
                for tweet in tweets]

    @staticmethod
    def __map_tweets_to_repost(tweets):
        return [Repost(tweet.get("tweet").get("id"),
                       User(
                            id=tweet.get("author").get("id"),
                            username=tweet.get("author").get("username"),
                            fullname=tweet.get("author").get("fullname")
                        ),
                       tweet.get("tweet").get("text"),
                       tweet.get("tweet").get("date"),
                       True,
                       User(
                            id=tweet.get("retweeter").get("id"),
                            username=tweet.get("retweeter").get("username"),
                            fullname=tweet.get("retweeter").get("fullname")
                        ),
                       tweet.get("date"),
                       ).to_dict()
                for tweet in tweets]
