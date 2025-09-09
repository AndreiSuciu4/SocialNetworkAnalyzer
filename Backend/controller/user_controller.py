import datetime
from functools import wraps

import jwt
from flask import request, make_response, jsonify


class UserController:
    def __init__(self, app, user_service):
        self.__app = app
        self.__user_service = user_service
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
        @self.__app.route('/user/login', methods=['POST'])
        def login():
            data = request.get_json()
            username = data['username']
            password = data['password']

            try:
                id, fullname = self.__user_service.login(username, password)
                token = jwt.encode(
                    {'id': id, 'username': username, 'fullname': fullname, 'exp': datetime.datetime.utcnow() + datetime.timedelta(minutes=1000)},
                    self.__app.config['SECRET_KEY'])
                return jsonify({'token': token})
            except Exception as e:
                return make_response(str(e), 401)

        @self.__app.route('/user/register', methods=['POST'])
        def register():
            data = request.get_json()
            fullname = data['fullname']
            username = data['username']
            password = data['password']

            try:
                id = self.__user_service.register(fullname, username, password)
                token = jwt.encode(
                    {'id': id, 'username': username, 'fullname': fullname,
                     'exp': datetime.datetime.utcnow() + datetime.timedelta(minutes=1000)},
                    self.__app.config['SECRET_KEY'])
                return jsonify({'token': token})
            except Exception as e:
                return make_response(str(e), 401)

        @self.__app.route('/followers', methods=['GET'])
        @self.token_required
        def get_followers(current_user):
            id = current_user.get("id")
            followers = self.__user_service.get_followers(id)
            return jsonify(followers)

        @self.__app.route('/followings', methods=['GET'])
        @self.token_required
        def get_followings(current_user):
            id = current_user.get("id")
            followers = self.__user_service.get_followings(id)
            return jsonify(followers)

        @self.__app.route('/followers/recommendation', methods=['GET'])
        @self.token_required
        def get_follower_recommendation(current_user):
            id = current_user.get("id")
            followers = self.__user_service.get_follower_recommendation(id)
            return jsonify(followers)

        @self.__app.route('/user/follow', methods=['POST'])
        @self.token_required
        def create_follow(current_user):
            follower_id = current_user.get("id")
            followee_id = request.args.get('followee-id')

            followee = self.__user_service.create_follow(follower_id, followee_id)

            return jsonify({'followee': followee.get("id")})

        @self.__app.route('/user/follow', methods=['DELETE'])
        @self.token_required
        def delete_follow(current_user):
            follower_id = current_user.get("id")
            followee_id = request.args.get('followee-id')

            followee = self.__user_service.delete_follow(follower_id, followee_id)

            return jsonify({'followee': followee.get("id")})

        @self.__app.route('/user/search', methods=['GET'])
        @self.token_required
        def search_users(current_user):
            user_id = current_user.get("id")
            query = request.args.get('query')

            users = self.__user_service.search_user(user_id, query)

            return jsonify(users)

        @self.__app.route('/community-graph', methods=['GET'])
        @self.token_required
        def get_community_graph(current_user):
            user_id = current_user.get("id")

            community_graph = self.__user_service.get_community_graph_by_id(user_id)
            return jsonify(community_graph)
