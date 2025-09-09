from functools import wraps

import jwt
from flask import request, jsonify


class TweetController:
    def __init__(self, app, user_service, tweet_service):
        self.__app = app
        self.__user_service = user_service
        self.__tweet_service = tweet_service
        self.__register_routes()

    def token_required(self, function):
        @wraps(function)
        def decorated(*args, **kwargs):
            token = None

            if 'x-access-token' in request.headers:
                token = request.headers['x-access-token']

            if not token:
                return jsonify({'message': 'Token is missing!'}), 401
            try:
                data = jwt.decode(token, self.__app.config['SECRET_KEY'], algorithms=['HS256'])
                current_user = self.__user_service.get_user_by_id(data["id"])
            except Exception as ex:
                return jsonify({'message': str(ex)}), 401

            return function(current_user, *args, **kwargs)

        return decorated

    def __register_routes(self):
        @self.__app.route('/tweet', methods=['POST'])
        @self.token_required
        def add_tweet(current_user):
            data = request.get_json()
            text = data['text']

            saved_tweet = self.__tweet_service.add_tweet(current_user.get("id"), text)
            return jsonify({'tweet': saved_tweet.get("id")})

        @self.__app.route('/tweet', methods=['DELETE'])
        @self.token_required
        def delete_tweet(current_user):
            tweet_id = request.args.get('tweet-id')
            user_id = current_user.get("id")

            self.__tweet_service.delete_tweet(user_id, tweet_id)
            return jsonify({'tweet': tweet_id})

        @self.__app.route('/tweet/text', methods=['GET'])
        @self.token_required
        def generate_tweet_content(current_user):
            text = request.args.get('query')

            return self.__tweet_service.generate_tweet_content(text)

        @self.__app.route('/tweet/community-recommendation', methods=['GET'])
        @self.token_required
        def get_tweet_recommendation_in_community(current_user):
            user_id = current_user.get('id')
            limit = request.args.get('limit')
            offset = request.args.get('offset')

            tweets = self.__tweet_service.recommend_tweets_in_community(user_id, limit, offset)

            return jsonify(tweets)

        @self.__app.route('/tweet/global-recommendation', methods=['GET'])
        @self.token_required
        def get_tweet_recommendation_global(current_user):
            user_id = current_user.get('id')
            limit = request.args.get('limit')
            offset = request.args.get('offset')

            tweets = self.__tweet_service.recommend_tweets_global(user_id, limit, offset)

            return jsonify(tweets)

        @self.__app.route('/tweets', methods=['GET'])
        @self.token_required
        def get_tweets_by_user_id(current_user):
            user_id = request.args.get('user-id')

            tweets = self.__tweet_service.get_tweets_by_user_id(user_id)
            return jsonify(tweets)

        @self.__app.route('/retweets', methods=['GET'])
        @self.token_required
        def get_retweets_by_user_id(current_user):
            user_id = request.args.get('user-id')

            retweets = self.__tweet_service.get_retweets_by_user_id(user_id)
            return jsonify(retweets)

        @self.__app.route('/tweet/retweet', methods=['POST'])
        @self.token_required
        def create_retweet(current_user):
            tweet_id = request.args.get('tweet-id')
            user_id = current_user.get("id")

            tweet = self.__tweet_service.create_retweet(user_id, tweet_id)
            return jsonify({'tweet': tweet.get("id")})

        @self.__app.route('/tweet/retweet', methods=['DELETE'])
        @self.token_required
        def delete_retweet(current_user):
            tweet_id = request.args.get('tweet-id')
            user_id = current_user.get("id")

            tweet = self.__tweet_service.delete_retweet(user_id, tweet_id)
            return jsonify({'tweet': tweet.get("id")})

        @self.__app.route('/hashtags/recommendation', methods=['GET'])
        @self.token_required
        def get_hashtags_recommendation(current_user):
            top_k = int(request.args.get('top-k'))
            user_id = current_user.get("id")

            hashtags = self.__tweet_service.get_hashtags_recommendation(user_id, top_k)

            return jsonify({'hashtags': hashtags})

        @self.__app.route('/tweets/search', methods=['GET'])
        @self.token_required
        def search_tweets(current_user):
            user_id = current_user.get("id")
            query = request.args.get('query')

            tweets = self.__tweet_service.search_tweet(user_id, query)

            return jsonify(tweets)
