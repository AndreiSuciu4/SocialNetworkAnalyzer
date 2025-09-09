from typing import Dict


class UserMetrics:
    def __init__(self, community_id, pagerank_score, betweenness_score, closeness_score):
        self.__community_id = community_id
        self.__pagerank_score = pagerank_score
        self.__betweenness_score = betweenness_score
        self.__closeness_score = closeness_score

    def get_community_id(self):
        return self.__community_id

    def set_community_id(self, value):
        self.__community_id = value

    def get_pagerank_score(self):
        return self.__pagerank_score

    def set_pagerank_score(self, value):
        self.__pagerank_score = value

    def get_betweenness_score(self):
        return self.__betweenness_score

    def set_betweenness_score(self, value):
        self.__betweenness_score = value

    def get_closeness_score(self):
        return self.__closeness_score

    def set_closeness_score(self, value):
        self.__closeness_score = value

    def to_dict(self) -> Dict[str, object]:
        return {
            "communityId": self.__community_id,
            "pagerankScore": self.__pagerank_score,
            "betweennessScore": self.__betweenness_score,
            "closenessScore": self.__closeness_score,
        }

    @classmethod
    def from_neo4j_row(cls, row: Dict[str, object]) -> "UserMetrics":
        return cls(
            username=row.get("username", ""),
            community_id=row.get("communityId"),
            pagerank_score=float(row.get("pagerankScore", 0.0)),
            betweenness_score=float(row.get("betweennessScore", 0.0)),
            closeness_score=float(row.get("closenessScore", 0.0)),
        )
