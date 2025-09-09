from __future__ import annotations


class UserGraph:
    def __init__(self, id, username, community_id, metrics, is_ego, neighbor_ids=None):
        self.__id = id
        self.__username = username
        self.__community_id = community_id
        self.__metrics = metrics
        self.__is_ego = is_ego
        self.__neighbor_ids = [] if neighbor_ids is None else neighbor_ids

    def get_id(self):
        return self.__id

    def set_id(self, value):
        self.__id = value

    def get_username(self):
        return self.__username

    def set_username(self, value):
        self.__username = value

    def get_community_id(self):
        return self.__community_id

    def set_community_id(self, value):
        self.__community_id = value

    def get_metrics(self):
        return self.__metrics

    def set_metrics(self, value):
        self.__metrics = value

    def is_ego(self):
        return self.__is_ego

    def set_is_ego(self, value):
        self.__is_ego = value

    def get_neighbor_ids(self):
        return self.__neighbor_ids

    def set_neighbor_ids(self, value):
        self.__neighbor_ids = value

    def add_neighbor(self, neighbor_id):
        nid = str(neighbor_id)
        if nid != self.__id and nid not in self.__neighbor_ids:
            self.__neighbor_ids.append(nid)

    def to_dict(self):
        return {
            "id": self.__id,
            "username": self.__username,
            "communityId": self.__community_id,
            "metrics": self.__metrics.to_dict(),
            "isEgo": self.__is_ego,
            "neighborIds": list(self.__neighbor_ids)
        }
