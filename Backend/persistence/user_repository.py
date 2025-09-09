class UserRepository:
    def __init__(self, driver):
        self.__driver = driver

    def get_user_by_username(self, username):
        with self.__driver.session(database="twitter") as session:
            result = session.read_transaction(self.__find_user, username)
            return result

    def create_user(self, fullname, username, password):
        with self.__driver.session(database="twitter") as session:
            result = session.write_transaction(self.__create_user, username, fullname, password)
            return result

    def get_user_by_id(self, id):
        with self.__driver.session(database="twitter") as session:
            result = session.read_transaction(self.__find_user_by_id, id)
            return result

    def create_follow(self, follower_id, followee_id):
        with self.__driver.session(database="twitter") as session:
            result = session.write_transaction(self.__create_follow, follower_id, followee_id)
            return result

    def delete_follow(self, follower_id, followee_id):
        with self.__driver.session(database="twitter") as session:
            result = session.write_transaction(self.__delete_follow, follower_id, followee_id)
            return result

    def get_followers(self, user_id):
        with self.__driver.session(database="twitter") as session:
            result = session.read_transaction(self.__get_followers, user_id)
            return result

    def get_followings(self, user_id):
        with self.__driver.session(database="twitter") as session:
            result = session.read_transaction(self.__get_followings, user_id)
            return result

    def recommend_influential_in_community(self, user_id, k=5):
        with self.__driver.session(database="twitter") as session:
            return session.read_transaction(self.__tx_recommend_influential_in_community, user_id, k)

    def get_global_influencers(self, user_id, k=5):
        with self.__driver.session(database="twitter") as session:
            return session.read_transaction(self.__tx_get_global_influencers, user_id, k)

    def recommend_connectors_within_community(self, user_id, k=5):
        with self.__driver.session(database="twitter") as session:
            return session.read_transaction(self.__tx_reco_connectors_bw_reach_pr, user_id, k)

    def search_users_by_name_prefix_in_community(self, user_id, query, k):
        with self.__driver.session(database="twitter") as session:
            return session.read_transaction(self.__tx_search_users_by_name_prefix_in_community, user_id, query, k)

    def search_users_by_name_prefix_global(self, user_id, query, k):
        with self.__driver.session(database="twitter") as session:
            return session.read_transaction(self.__tx_search_users_by_name_prefix_global, user_id, query, k)

    def get_community_graph(self, user_id, limit_users):
        with self.__driver.session(database="twitter") as s:
            return s.read_transaction(self.__tx_community_graph, user_id, limit_users)

    @staticmethod
    def __find_user_by_id(tx, user_id):
        query = """
                MATCH (u:User)
                WHERE u.id = $user_id
                RETURN u
            """
        result = tx.run(query, user_id=user_id)
        record = result.single()
        if record:
            return record["u"]
        return None

    @staticmethod
    def __find_user(tx, username):
        query = """
           MATCH (u:User {username: $username})
           RETURN u
           """
        res = tx.run(query, username=username)
        record = res.single()
        if record:
            return record["u"]
        return None

    @staticmethod
    def __create_user(tx, username, fullname, password):
        query = """
            MATCH (c:Counter {name: "global"})
            SET c.userId = c.userId + 1
            WITH c.userId AS newId
            CREATE (u:User {
                id: newId,
                username: $username,
                fullname: $fullname,
                password: $password
            })
            RETURN u
            """
        res = tx.run(query, username=username, fullname=fullname, password=password)
        record = res.single()

        if record:
            return record["u"]
        return None

    @staticmethod
    def __create_follow(tx, follower_id, followee_id):
        query = """
            MATCH (follower:User {id: $follower_id})
            MATCH (followee:User {id: $followee_id})
            CREATE (follower)-[r:FOLLOWS]->(followee)
            RETURN followee
        """
        result = tx.run(query,
                        follower_id=int(follower_id),
                        followee_id=int(followee_id)
                        )
        record = result.single()
        return record["followee"] if record else None

    @staticmethod
    def __delete_follow(tx, follower_id, followee_id):
        query = """
            MATCH (follower:User {id: $follower_id})-[r:FOLLOWS]->(followee:User {id: $followee_id})
            DELETE r
            RETURN followee
        """
        result = tx.run(query,
                        follower_id=int(follower_id),
                        followee_id=int(followee_id))
        record = result.single()
        return record["followee"] if record else None

    @staticmethod
    def __get_followers(tx, user_id):
        query = """
            MATCH (follower:User)-[:FOLLOWS]->(u:User {id: $user_id})
            RETURN follower AS user, EXISTS { MATCH (u)-[:FOLLOWS]->(follower) } AS followed
        """
        result = tx.run(query, user_id=int(user_id))
        return [record.data() for record in result]

    @staticmethod
    def __get_followings(tx, user_id):
        query = """
                MATCH (u:User {id: $user_id})-[:FOLLOWS]->(followee:User)
                RETURN followee AS user
            """
        result = tx.run(query, user_id=int(user_id))
        return [record.data() for record in result]

    @staticmethod
    def get_community_id(tx, user_id):
        rec = tx.run("""
                MATCH (u:User {id: $user_id})
                RETURN u.communityId AS communityId
            """, user_id=user_id).single()

        return rec["communityId"] if rec and rec["communityId"] is not None else None

    @staticmethod
    def __tx_recommend_influential_in_community(tx, user_id, k):
        query_reco_influential_in_community = """
            MATCH (currentUser:User {id: $uid})
            WITH currentUser, currentUser.communityId AS communityId
            MATCH (candidateUser:User)
            WHERE candidateUser.communityId = communityId
              AND candidateUser.id <> currentUser.id
              AND NOT EXISTS { MATCH (currentUser)-[:FOLLOWS]->(candidateUser) }

            WITH currentUser, collect(candidateUser) AS candidateUsers
            WITH currentUser, candidateUsers,
                 reduce(m=0.0, n IN candidateUsers |
                    CASE WHEN coalesce(n.pagerankScore,0.0) > m THEN coalesce(n.pagerankScore,0.0) ELSE m END
                 ) AS pagerankMax,
                 reduce(m=0.0, n IN candidateUsers |
                    CASE WHEN coalesce(n.closeness,0.0) > m THEN coalesce(n.closeness,0.0) ELSE m END
                 ) AS closenessMax,
                 reduce(m=0.0, n IN candidateUsers |
                    CASE WHEN coalesce(n.betweenness,0.0) > m THEN coalesce(n.betweenness,0.0) ELSE m END
                 ) AS betweennessMax
            UNWIND candidateUsers AS candidateUser

            WITH candidateUser,
                 coalesce(candidateUser.pagerankScore,0.0) AS pagerankScore,
                 coalesce(candidateUser.closeness,0.0)     AS closenessScore,
                 coalesce(candidateUser.betweenness,0.0)   AS betweennessScore,
                 pagerankMax, closenessMax, betweennessMax

            WITH candidateUser,
                 (CASE WHEN pagerankMax=0   THEN 0 ELSE pagerankScore/pagerankMax END)     AS pagerankNorm,
                 (CASE WHEN closenessMax=0  THEN 0 ELSE closenessScore/closenessMax END)   AS closenessNorm,
                 (CASE WHEN betweennessMax=0 THEN 0 ELSE log(1.0+betweennessScore)/log(1.0+betweennessMax) END) AS betweennessNorm,
                 pagerankScore, closenessScore, betweennessScore

            WITH candidateUser,
                 (0.6*pagerankNorm + 0.3*closenessNorm + 0.1*betweennessNorm) AS score,
                 pagerankScore, closenessScore, betweennessScore
            RETURN candidateUser AS candidate
            ORDER BY score DESC, pagerankScore DESC
            LIMIT $k
        """

        records = tx.run(query_reco_influential_in_community, uid=int(user_id), k=int(k))
        recommended_candidates = [rec["candidate"] for rec in records]

        return recommended_candidates

    @staticmethod
    def __tx_get_global_influencers(tx, user_id, k):
        query = """
            MATCH (u:User {id: $uid})
            MATCH (candidate:User)
            WHERE candidate.id <> u.id
              AND coalesce(u.communityId, '__NULL__') <> coalesce(candidate.communityId, '__NULL__')
              AND NOT EXISTS { MATCH (u)-[:FOLLOWS]->(candidate) }
            WITH u, candidate, coalesce(candidate.pagerankScore, 0.0) AS pr
            RETURN candidate
            ORDER BY pr DESC
            LIMIT $k
        """

        result = tx.run(query, uid=int(user_id), k=int(k))

        return [record["candidate"] for record in result]

    @staticmethod
    def __tx_reco_connectors_bw_reach_pr(tx, user_id, k):
        query_reco_connectors = """
            MATCH (currentUser:User {id: $uid})
            WITH currentUser, currentUser.communityId AS communityId
            MATCH (candidateUser:User)
            WHERE candidateUser.communityId = communityId
              AND candidateUser.id <> currentUser.id
              AND NOT EXISTS { MATCH (currentUser)-[:FOLLOWS]->(candidateUser) }

            OPTIONAL MATCH (candidateUser)-[:FOLLOWS]->(outNeighbor:User)
            WITH currentUser, communityId, candidateUser,
                 collect(DISTINCT outNeighbor.communityId) AS outNeighborCommunities,
                 count(outNeighbor) AS outCount

            OPTIONAL MATCH (candidateUser)<-[:FOLLOWS]-(inNeighbor:User)
            WITH currentUser, communityId, candidateUser, outNeighborCommunities,
                 collect(DISTINCT inNeighbor.communityId) AS inNeighborCommunities,
                 outCount, count(inNeighbor) AS inCount

            WITH currentUser, communityId, candidateUser,
                 (outCount + inCount) AS degreeCount,
                 outNeighborCommunities + inNeighborCommunities AS neighborCommunities
            UNWIND neighborCommunities AS neighborCommunityId
            WITH currentUser, communityId, candidateUser, degreeCount, neighborCommunityId
            WHERE neighborCommunityId IS NOT NULL AND neighborCommunityId <> communityId

            WITH candidateUser,
                 count(DISTINCT neighborCommunityId) AS externalReach,
                 coalesce(candidateUser.betweenness,0.0) AS betweennessScore,
                 coalesce(candidateUser.pagerankScore,0.0) AS pagerankScore

            WITH collect({
                   candidate: candidateUser,
                   reach: externalReach,
                   bw: betweennessScore,
                   pr: pagerankScore
                 }) AS candidatesData

            WITH candidatesData,
                 reduce(m=0.0, r IN candidatesData | CASE WHEN r.pr > m THEN r.pr ELSE m END) AS pr_max,
                 reduce(m=0.0, r IN candidatesData | CASE WHEN r.bw > m THEN r.bw ELSE m END) AS bw_max,
                 reduce(m=0,   r IN candidatesData | CASE WHEN r.reach > m THEN r.reach ELSE m END) AS reach_max

            UNWIND candidatesData AS candidateRow
            WITH candidateRow.candidate AS candidateUser,
                 (CASE WHEN pr_max=0 THEN 0 ELSE candidateRow.pr/pr_max END) AS pr_n,
                 (CASE WHEN bw_max=0 THEN 0 ELSE log(1.0+candidateRow.bw)/log(1.0+bw_max) END) AS bw_n,
                 (CASE WHEN reach_max=0 THEN 0 ELSE toFloat(candidateRow.reach)/toFloat(reach_max) END) AS reach_n,
                 candidateRow.reach AS externalReach

            WITH candidateUser, externalReach, pr_n, bw_n, reach_n,
                 ($w_bw*bw_n + $w_reach*reach_n + $w_pr*pr_n) AS score
            RETURN candidateUser AS candidate
            ORDER BY score DESC, bw_n DESC, reach_n DESC, pr_n DESC
            LIMIT $k
        """
        records = tx.run(
            query_reco_connectors,
            uid=user_id,
            k=int(k),
            w_bw=0.6,
            w_reach=0.2,
            w_pr=0.2
        )

        recommended_candidates = [rec["candidate"] for rec in records]
        return recommended_candidates

    @staticmethod
    def __tx_search_users_by_name_prefix_in_community(tx, uid, q, k):
        query_search_users_in_community = """
        MATCH (currentUser:User {id:$uid})
        WITH currentUser.communityId AS communityId, toLower($q) AS searchTerm, $uid AS currentUserId

        CALL {
          WITH communityId, searchTerm, currentUserId
          MATCH (candidateUser:User)
          WHERE candidateUser.communityId = communityId
            AND candidateUser.id <> currentUserId
            AND toLower(candidateUser.fullname) STARTS WITH searchTerm
          RETURN candidateUser AS u
          UNION
          WITH communityId, searchTerm, currentUserId
          MATCH (candidateUser:User)
          WHERE candidateUser.communityId = communityId
            AND candidateUser.id <> currentUserId
            AND toLower(candidateUser.username) STARTS WITH searchTerm
          RETURN candidateUser AS u
        }

        WITH DISTINCT u, currentUserId
        RETURN u,
               EXISTS { MATCH (:User {id: currentUserId})-[:FOLLOWS]->(u) } AS followed
        ORDER BY u.fullname ASC
        LIMIT $limit
        """
        records = tx.run(query_search_users_in_community, uid=uid, q=q, limit=int(k))
        search_results = [
            {"user": record["u"], "followed": record["followed"]}
            for record in records
        ]
        return search_results

    @staticmethod
    def __tx_search_users_by_name_prefix_global(tx, uid, q, k):
        query_search_users = """
        WITH toLower($q) AS searchTerm, $uid AS currentUserId

        CALL {
          WITH searchTerm, currentUserId
          MATCH (candidateUser:User)
          WHERE candidateUser.id <> currentUserId
            AND toLower(candidateUser.fullname) STARTS WITH searchTerm
          RETURN candidateUser AS u
          UNION
          WITH searchTerm, currentUserId
          MATCH (candidateUser:User)
          WHERE candidateUser.id <> currentUserId
            AND toLower(candidateUser.username) STARTS WITH searchTerm
          RETURN candidateUser AS u
        }

        WITH DISTINCT u, currentUserId
        RETURN u,
               EXISTS { MATCH (:User {id: currentUserId})-[:FOLLOWS]->(u) } AS followed
        ORDER BY u.fullname ASC
        LIMIT $limit
        """
        records = tx.run(query_search_users, uid=uid, q=q, limit=int(k))
        search_results = [
            {"user": record["u"], "followed": record["followed"]}
            for record in records
        ]
        return search_results

    @staticmethod
    def __tx_community_graph(tx, uid, k_users):
        query_ids = """
            MATCH (centerUser:User {id:$uid})
            WITH centerUser, centerUser.communityId AS communityId, toInteger($k) AS k

            MATCH (communityMember:User)
            WHERE communityMember.communityId = communityId AND communityMember.id <> centerUser.id
            WITH centerUser, communityId, k, communityMember
            ORDER BY communityMember.id ASC
            WITH centerUser, communityId, k, collect(communityMember)[0..k] AS communitySample

            WITH centerUser, communityId, k, communitySample,
                 CASE WHEN k - size(communitySample) > 0 THEN k - size(communitySample) ELSE 0 END AS remainingQuota

            OPTIONAL MATCH (a:User)-[:FOLLOWS]->(b:User)
            WHERE a.communityId = communityId
            WITH centerUser, communityId, communitySample, remainingQuota, collect(DISTINCT b.communityId) AS outgoingCommunities

            OPTIONAL MATCH (a2:User)<-[:FOLLOWS]-(b2:User)
            WHERE a2.communityId = communityId
            WITH centerUser, communityId, communitySample, remainingQuota, outgoingCommunities, collect(DISTINCT b2.communityId) AS incomingCommunities

            WITH centerUser, communitySample, remainingQuota,
                 [c IN outgoingCommunities + incomingCommunities WHERE c IS NOT NULL AND c <> communityId] AS neighborCommunities

            UNWIND neighborCommunities AS neighborCommunityId
            MATCH (neighborUser:User)
            WHERE neighborUser.communityId = neighborCommunityId AND neighborUser.id <> centerUser.id
            WITH centerUser, communitySample, remainingQuota, neighborUser
            ORDER BY neighborUser.id ASC
            WITH centerUser, communitySample, remainingQuota, collect(DISTINCT neighborUser) AS allNeighborUsers
            WITH centerUser, communitySample, allNeighborUsers[0..remainingQuota] AS neighborSample

            WITH [centerUser] + communitySample + neighborSample AS selectedNodes
            RETURN [x IN selectedNodes | x.id] AS nodeIds;
        """
        ids_record = tx.run(query_ids, uid=uid, k=int(k_users)).single()

        if ids_record is None:
            return None
        user_ids = ids_record["nodeIds"]

        query_nodes = """
            UNWIND $ids AS id
            MATCH (u:User {id:id})
            RETURN u.id AS id,
                   u.username AS username,
                   u.communityId AS communityId
        """
        user_nodes = [dict(r) for r in tx.run(query_nodes, ids=user_ids)]

        query_edges = """
            WITH $ids AS ids
            CALL {
              WITH ids
              UNWIND ids AS sourceId
              MATCH (sourceUser:User {id:sourceId})-[:FOLLOWS]->(targetUser:User)
              WHERE targetUser.id IN ids AND targetUser.id <> sourceUser.id
              RETURN sourceUser.id AS src, targetUser.id AS dst
              UNION
              WITH ids
              UNWIND ids AS sourceId
              MATCH (sourceUser:User {id:sourceId})-[:RETWEETED]->(:Tweet)<-[:POSTED]-(targetUser:User)
              WHERE targetUser.id IN ids AND targetUser.id <> sourceUser.id
              RETURN sourceUser.id AS src, targetUser.id AS dst
            }
            WITH CASE WHEN src < dst THEN src ELSE dst END AS edgeSource,
                 CASE WHEN src < dst THEN dst ELSE src END AS edgeTarget
            RETURN DISTINCT edgeSource AS source, edgeTarget AS target
            ORDER BY edgeSource ASC, edgeTarget ASC
        """

        edge_list = [dict(r) for r in tx.run(query_edges, ids=user_ids)]

        query_metrics = """
            UNWIND $ids AS id
            MATCH (u:User {id:id})
            RETURN
              u.id AS id,
              u.username AS username,
              u.communityId AS communityId,
              coalesce(u.pagerankScore, 0.0)    AS pagerankScore,
              coalesce(u.betweenness, 0.0)      AS betweennessScore,
              coalesce(u.closeness, 0.0)        AS closenessScore
            ORDER BY username ASC
        """
        user_metrics = [dict(r) for r in tx.run(query_metrics, ids=user_ids)]

        return {
            "users": user_nodes,
            "metrics": user_metrics,
            "edges": edge_list,
        }

