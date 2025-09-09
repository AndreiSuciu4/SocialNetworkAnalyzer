import bcrypt

from model.user import User
from model.user_followed import UserFollowed
from model.user_graph import UserGraph
from model.user_metrics import UserMetrics


class UserService:
    def __init__(self, user_repository):
        self.__user_repository = user_repository

    def login(self, username, password):
        user = self.__user_repository.get_user_by_username(username)
        if user is None:
            raise Exception("User not found!")

        encoded_password = user.get('password')

        is_valid = bcrypt.checkpw(password.encode('utf-8'), encoded_password.encode('utf-8'))

        if not is_valid:
            raise Exception("Invalid password!")

        return user.get("id"), user.get("fullname")

    def register(self, fullname, username, password):
        encoded_password = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=8)).decode("utf-8")

        try:
            user = self.__user_repository.create_user(fullname, username, encoded_password)
            return user.get("id")
        except Exception as e:
            raise Exception('Invalid data!')

    def get_user_by_id(self, id):
        user = self.__user_repository.get_user_by_id(id)
        if user is None:
            raise Exception("User not found!")

        return user

    def create_follow(self, follower_id, followee_id):
        return self.__user_repository.create_follow(follower_id, followee_id)

    def delete_follow(self, follower_id, followee_id):
        return self.__user_repository.delete_follow(follower_id, followee_id)

    def get_followers(self, user_id):
        followers = self.__user_repository.get_followers(user_id)

        return UserService.__map_records_to_user_followed(followers)

    def get_followings(self, user_id):
        followers = self.__user_repository.get_followings(user_id)

        return UserService.__map_records_to_user_followed(followers)

    def get_follower_recommendation(self, user_id):
        community_recommendation = self.__user_repository.recommend_influential_in_community(user_id)
        global_recommendation = self.__user_repository.get_global_influencers(user_id)
        connectors_recommendation = self.__user_repository.recommend_connectors_within_community(user_id)

        recommendation = UserService.__map_records_to_users(community_recommendation) + \
                         UserService.__map_records_to_users(global_recommendation) + \
                         UserService.__map_records_to_users(connectors_recommendation)

        return UserService.__unique_by_id(recommendation)

    def search_user(self, user_id, query):
        k = 5

        users_community = self.__user_repository.search_users_by_name_prefix_in_community(user_id, query, k)
        if len(users_community) == k:
            return UserService.__map_records_to_user_followed(users_community)

        users_global = self.__user_repository.search_users_by_name_prefix_global(user_id, query,
                                                                                 k - len(users_community))
        return UserService.__map_records_to_user_followed(users_community) + UserService.__map_records_to_user_followed(
            users_global)

    def get_community_graph_by_id(self, user_id):
        raw = self.__user_repository.get_community_graph(user_id, 500)
        if raw is None:
            return None
        users = raw["users"]
        edges = raw["edges"]
        metrics = {r["id"]: UserService.__map_records_to_user_metrics(r) for r in raw["metrics"]}

        users_dict = {}
        for u in users:
            uid = u.get("id")
            user_metrics = metrics[uid]
            users_dict[uid] = UserService.__map_records_to_user_graph(user_id, u, user_metrics)

        for e in edges:
            a = e.get("source")
            b = e.get("target")

            ua = users_dict.get(a)
            vb = users_dict.get(b)

            ua.add_neighbor(b)
            vb.add_neighbor(a)

        return [user.to_dict() for user in users_dict.values()]

    @staticmethod
    def __map_records_to_users(records):
        return [User(
            id=record.get("id"),
            username=record.get("username"),
            fullname=record.get("fullname")
        ).to_dict() for record in records]

    @staticmethod
    def __map_records_to_user_followed(records):
        return [UserFollowed(
            id=record.get("user").get("id"),
            username=record.get("user").get("username"),
            fullname=record.get("user").get("fullname"),
            followed=True if record.get("followed") is None else record.get("followed")
        ).to_dict() for record in records]

    @staticmethod
    def __map_records_to_user_metrics(record):
        return UserMetrics(
            community_id=record.get("communityId"),
            pagerank_score=record.get("pagerankScore"),
            betweenness_score=record.get("betweennessScore"),
            closeness_score=record.get("closenessScore")
        )

    @staticmethod
    def __map_records_to_user_graph(uid, record, metrics):
        return UserGraph(
            id=record.get("id"),
            username=record.get("username", ""),
            community_id=record.get("communityId"),
            is_ego=record.get("isEgo", uid == record.get("id")),
            neighbor_ids=record.get("neighborIds"),
            metrics=metrics
        )

    @staticmethod
    def __unique_by_id(items):
        seen = set()
        out = []
        for obj in items:
            oid = obj["id"]
            if oid in seen:
                continue
            seen.add(oid)
            out.append(obj)
        return out
