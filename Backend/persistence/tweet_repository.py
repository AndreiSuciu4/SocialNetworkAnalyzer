from persistence.user_repository import UserRepository


class TweetRepository:
    def __init__(self, driver):
        self.__driver = driver

    def add_tweet(self, user_id, text, hashtags, date):
        with self.__driver.session(database="twitter") as session:
            result = session.write_transaction(self.__create_tweet, user_id, text, hashtags, date)
            return result

    def delete_tweet(self, user_id, tweet_id):
        with self.__driver.session(database="twitter") as session:
            session.write_transaction(self.__delete_tweet, user_id, tweet_id)

    def add_retweet(self, user_id, tweet_id, date):
        with self.__driver.session(database="twitter") as session:
            result = session.write_transaction(self.__create_retweet, user_id, tweet_id, date)
            return result

    def delete_retweet(self, user_id, tweet_id):
        with self.__driver.session(database="twitter") as session:
            result = session.write_transaction(self.__delete_retweet, user_id, tweet_id)
            return result

    def get_tweets_by_user_id(self, user_id):
        with self.__driver.session(database="twitter") as session:
            result = session.read_transaction(self.__get_tweets_by_user_id, user_id)
            return result

    def get_retweets_by_user_id(self, user_id):
        with self.__driver.session(database="twitter") as session:
            result = session.read_transaction(self.__get_retweets_by_user_id, user_id)
            return result

    def get_top_hashtags_in_community(self, user_id, top_k):
        with self.__driver.session(database="twitter") as session:
            return session.read_transaction(self.__tx_top_hashtags_in_community, user_id, top_k)

    def get_top_hashtags_global(self, top_k):
        with self.__driver.session(database="twitter") as session:
            return session.read_transaction(self.__tx_top_hashtags_global, top_k)

    def search_tweets_by_text_in_community(self, user_id, query, k):
        with self.__driver.session(database="twitter") as session:
            return session.read_transaction(self.__search_tweets_by_text_in_community, user_id, query, k)

    def search_tweets_by_text_global(self, query, k):
        with self.__driver.session(database="twitter") as session:
            return session.read_transaction(self.__tx_search_tweets_by_text_global, query, k)

    def recommend_tweets_in_community(self, user_id, limit, offset):
        with self.__driver.session(database="twitter") as session:
            return session.read_transaction(self.__tx_recommend_tweets_in_community, user_id, limit, offset)

    def recommend_tweets_global(self, user_id, limit, offset):
        with self.__driver.session(database="twitter") as session:
            return session.read_transaction(self.__tx_recommend_tweets_global, user_id, limit, offset)

    @staticmethod
    def __create_tweet(tx, user_id, text, hashtags, date):
        query = """
            MATCH (u:User)
            WHERE u.id = $user_id
            MATCH (c:Counter {name: "global"})
            SET c.tweetId = c.tweetId + 1
            WITH u, c.tweetId AS newTweetId
            CREATE (t:Tweet {
                id: newTweetId,
                text: $text,
                hashtags: $hashtags
            })
            CREATE (u)-[:POSTED {date: $date}]->(t)
            RETURN t
        """
        result = tx.run(query,
                        user_id=user_id,
                        text=text,
                        hashtags=hashtags,
                        date=date)
        record = result.single()
        return record["t"] if record else None

    @staticmethod
    def __delete_tweet(tx, user_id, tweet_id):
        query = """
            MATCH (u:User {id: $user_id})-[:POSTED]->(t:Tweet {id: $tweet_id})
            OPTIONAL MATCH (other:User)-[r:RETWEETED]->(t)
            DETACH DELETE t, r
            """
        tx.run(query, user_id=int(user_id), tweet_id=int(tweet_id)).single()

    @staticmethod
    def __create_retweet(tx, user_id, tweet_id, date):
        query = """
                MATCH (u:User {id: $user_id})
                MATCH (t:Tweet {id: $tweet_id})
                CREATE (u)-[:RETWEETED {date: $date}]->(t)
                RETURN t
            """
        result = tx.run(query,
                        user_id=int(user_id),
                        tweet_id=int(tweet_id),
                        date=date)
        record = result.single()
        return record["t"] if record else None

    @staticmethod
    def __delete_retweet(tx, user_id, tweet_id):
        query = """
            MATCH (u:User {id: $user_id})-[r:RETWEETED]->(t:Tweet {id: $tweet_id})
            DELETE r
            RETURN t
        """
        result = tx.run(query,
                        user_id=int(user_id),
                        tweet_id=int(tweet_id))
        record = result.single()
        return record["t"] if record else 0

    @staticmethod
    def __get_tweets_by_user_id(tx, user_id):
        query = """
                MATCH (u:User {id: $user_id})-[r:POSTED]->(t:Tweet)
                RETURN t, r.date AS date, u
                ORDER BY r.date DESC
            """
        result = tx.run(query, user_id=int(user_id))
        return [{"author": record["u"], "tweet": record["t"], "date": record["date"]} for record in result]

    @staticmethod
    def __get_retweets_by_user_id(tx, user_id):
        query = """
            MATCH (retweeter:User {id: $user_id})-[r:RETWEETED]->(t:Tweet)<-[:POSTED]-(author:User)
            RETURN t, r.date AS date, author, retweeter
            ORDER BY r.date DESC
        """
        result = tx.run(query, user_id=int(user_id))
        return [
            {
                "tweet": record["t"],
                "date": record["date"],
                "author": record["author"],
                "retweeter": record["retweeter"]
            }
            for record in result
        ]

    @staticmethod
    def __tx_top_hashtags_in_community(tx, user_id, top_k):
        communityId = UserRepository.get_community_id(tx, user_id)

        if communityId is None:
            return []

        query_top_hashtags = """
            MATCH (userNode:User) WHERE userNode.communityId = $cid
            MATCH (userNode)-[:POSTED]->(tweetNode:Tweet)
            UNWIND coalesce(tweetNode.hashtags, []) AS rawHashtag
            WITH toLower(trim(rawHashtag)) AS normalizedHashtag
            WHERE normalizedHashtag IS NOT NULL AND normalizedHashtag <> ''
            RETURN normalizedHashtag AS hashtag, count(*) AS frequency
            ORDER BY frequency DESC
            LIMIT $k
        """

        records = tx.run(query_top_hashtags, k=int(top_k), cid=communityId)
        top_hashtags = [row["hashtag"] for row in records]
        return top_hashtags

    @staticmethod
    def __tx_top_hashtags_global(tx, top_k):
        records = tx.run("""
            MATCH (:User)-[:POSTED]->(tweetNode:Tweet)
            UNWIND coalesce(tweetNode.hashtags, []) AS rawHashtag
            WITH toLower(trim(rawHashtag)) AS normalizedHashtag
            WHERE normalizedHashtag IS NOT NULL AND normalizedHashtag <> ''
            RETURN normalizedHashtag AS hashtag, count(*) AS frequency
            ORDER BY frequency DESC
            LIMIT $k
        """, k=int(top_k))

        top_hashtags = [row["hashtag"] for row in records]
        return top_hashtags

    @staticmethod
    def __tx_search_tweets_by_text_global(tx, uid, q, k):
        query = """
            CALL db.index.fulltext.queryNodes('tweetTextFT', $q) YIELD node, score
            WHERE node:Tweet
            WITH node AS t, score
            OPTIONAL MATCH (u:User)-[p:POSTED]->(t)
            RETURN t, u, score, p.date AS date,
                EXISTS { MATCH (:User {id:$uid})-[:RETWEETED]->(t) } AS retweetedByUser
            ORDER BY score DESC, t.id ASC
            LIMIT $limit
            """

        result = tx.run(query, uid=uid, q=q, limit=int(k))
        return [{"tweet": record["t"], "author": record["u"], "date": record["date"], "retweeted": record["retweeted"]}
                for record in result]

    @staticmethod
    def __search_tweets_by_text_in_community(tx, user_id, q, k):
        query_search_tweets_in_community = """
        MATCH (currentUser:User {id:$uid})
        CALL db.index.fulltext.queryNodes('tweetTextFT', $q) YIELD node, score
        WHERE node:Tweet
        WITH currentUser, node AS tweetNode, score
        MATCH (authorUser:User)-[postedRel:POSTED]->(tweetNode)
        WHERE authorUser.communityId = currentUser.communityId
        RETURN tweetNode AS tweet, authorUser AS author, score, postedRel.date AS date,
               EXISTS { MATCH (:User {id:$uid})-[:RETWEETED]->(tweetNode) } AS retweeted
        ORDER BY score DESC, tweet.id ASC
        LIMIT $limit
        """
        records = tx.run(query_search_tweets_in_community, uid=user_id, q=q, limit=int(k))
        tweets_found = [
            {"tweet": row["tweet"], "author": row["author"], "date": row["date"], "retweeted": row["retweeted"]}
            for row in records
        ]
        return tweets_found

    @staticmethod
    def __tx_recommend_tweets_in_community(session,
                                           user_id,
                                           limit,
                                           offset,
                                           w_pr=0.7,
                                           w_rt=0.3):
        query_recommend_tweets_in_community = """
        MATCH (currentUser:User {id:$uid})
        WITH currentUser, currentUser.communityId AS communityId

        CALL {
          WITH currentUser, communityId
          MATCH (authorUser:User {communityId: communityId})-[postedRel:POSTED]->(tweetNode:Tweet)
          WHERE authorUser.id <> currentUser.id
            AND NOT EXISTS { MATCH (currentUser)-[:RETWEETED]->(tweetNode) }
          WITH authorUser, tweetNode,
               coalesce(authorUser.pagerankScore, 0.0) AS authorPagerank,
               coalesce(tweetNode.retweets, 0) +
               COUNT { (:User)-[:RETWEETED]->(tweetNode) } AS retweetCount,
               coalesce(tweetNode.date, postedRel.date) AS tweetDate
          RETURN authorUser AS author, tweetNode AS tweet, authorPagerank AS pr, retweetCount AS rt, tweetDate AS dt
        }

        WITH collect({author:author, tweet:tweet, pr:pr, rt:rt, dt:dt}) AS tweetRows
        WHERE size(tweetRows) > 0

        UNWIND tweetRows AS row1
        WITH collect(row1) AS tweetRows, max(row1.pr) AS maxPagerank, max(row1.rt) AS maxRetweets

        UNWIND tweetRows AS row
        WITH row, maxPagerank, maxRetweets
        WITH row.author AS author, row.tweet AS tweet, row.dt AS date,
             CASE WHEN maxPagerank = 0 THEN 0.0 ELSE row.pr / maxPagerank END AS pagerankNorm,
             CASE WHEN maxRetweets = 0 THEN 0.0 ELSE row.rt / maxRetweets END AS retweetNorm

        WITH author, tweet, date, ($w_pr*pagerankNorm + $w_rt*retweetNorm) AS score
        ORDER BY score DESC
        RETURN tweet AS tweet, author AS author, date AS date, false AS retweeted
        SKIP $offset
        LIMIT $limit
        """

        records = session.run(query_recommend_tweets_in_community, {
            "uid": user_id,
            "w_pr": w_pr,
            "w_rt": w_rt,
            "offset": int(offset),
            "limit": int(limit),
        })

        return [dict(record) for record in records]

    @staticmethod
    def __tx_recommend_tweets_global(session,
                                     user_id,
                                     limit,
                                     offset,
                                     w_pr=0.7,
                                     w_rt=0.3):
        query_recommend_tweets_global = """
        MATCH (currentUser:User {id:$uid})
        WITH currentUser

        CALL {
          WITH currentUser
          MATCH (authorUser:User)-[postedRel:POSTED]->(tweetNode:Tweet)
          WHERE authorUser.id <> currentUser.id
            AND (currentUser.communityId IS NULL OR authorUser.communityId <> currentUser.communityId)
            AND NOT EXISTS { MATCH (currentUser)-[:RETWEETED]->(tweetNode) }
          WITH authorUser, tweetNode,
               coalesce(authorUser.pagerankScore, 0.0) AS authorPagerank,
               coalesce(tweetNode.retweets, 0) +
               COUNT { (:User)-[:RETWEETED]->(tweetNode) } AS retweetCount,
               coalesce(tweetNode.date, postedRel.date) AS tweetDate
          RETURN authorUser AS author, tweetNode AS tweet, authorPagerank AS pr, retweetCount AS rt, tweetDate AS dt  LIMIT 20000
        }

        WITH collect({author:author, tweet:tweet, pr:pr, rt:rt, dt:dt}) AS tweetRows
        WHERE size(tweetRows) > 0

        UNWIND tweetRows AS row1
        WITH collect(row1) AS tweetRows, max(row1.pr) AS maxPagerank, max(row1.rt) AS maxRetweets

        UNWIND tweetRows AS row
        WITH row, maxPagerank, maxRetweets
        WITH row.author AS author, row.tweet AS tweet, row.dt AS date,
             CASE WHEN maxPagerank = 0 THEN 0.0 ELSE row.pr / maxPagerank END AS pagerankNorm,
             CASE WHEN maxRetweets = 0 THEN 0.0 ELSE row.rt / maxRetweets END AS retweetNorm

        WITH author, tweet, date, ($w_pr*pagerankNorm + $w_rt*retweetNorm) AS score
        ORDER BY score DESC
        RETURN tweet AS tweet, author AS author, date AS date, false AS retweeted
        SKIP $offset
        LIMIT $limit
        """

        records = session.run(query_recommend_tweets_global, {
            "uid": user_id,
            "w_pr": float(w_pr),
            "w_rt": float(w_rt),
            "offset": int(offset),
            "limit": int(limit),
        })

        return [dict(record) for record in records]
