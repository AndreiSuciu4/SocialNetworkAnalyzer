from zoneinfo import ZoneInfo

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger


class CommunitiesAndRankingJob:
    def __init__(self, driver):
        self.__driver = driver
        self.__scheduler = BlockingScheduler(
            timezone=ZoneInfo("Europe/Bucharest"),
            job_defaults={"coalesce": True, "max_instances": 1},
        )

    def __job(self):
        print("Starting job")
        with self.__driver.session(database="twitter") as session:
            CommunitiesAndRankingJob.create_undirected_follow_and_retweet_graph(session)
            CommunitiesAndRankingJob.run_louvain(session, "undirectedRetweetsFollowGraph")
            CommunitiesAndRankingJob.create_directed_follow_and_retweet_graph(session)
            CommunitiesAndRankingJob.run_pagerank(session, 'directedRetweetsFollowGraph')
            CommunitiesAndRankingJob.run_betweenness(session, 'directedRetweetsFollowGraph')
            CommunitiesAndRankingJob.create_reverse_follow_and_retweet_graph(session)
            CommunitiesAndRankingJob.run_closeness(session, 'reverseRetweetsFollowGraph')

    def start(self):
        self.__scheduler.add_job(
            self.__job,
            CronTrigger(hour=19, minute=25, second=0),
            id="communities_ranking_job",
            misfire_grace_time=3600,
            replace_existing=True,
        )
        self.__scheduler.start()

    @staticmethod
    def create_undirected_follow_and_retweet_graph(
            session,
            graph_name='undirectedRetweetsFollowGraph',
            w_follow=1.0,
            w_retweet=1.0,
            tau=1.68,
    ):
        print(f"Starting to create graph: {graph_name}")
        CommunitiesAndRankingJob.drop_graph_if_exists(session, graph_name)

        cypher = """
            MATCH (u1:User)-[:FOLLOWS]->(u2:User)
            WHERE coalesce(u1.isHub, false) = false
              AND coalesce(u2.isHub, false) = false
              AND (NOT (u2)-[:FOLLOWS]->(u1) OR id(u1) < id(u2))

            WITH u1, u2,
                 toInteger(EXISTS { MATCH (u1)-[:FOLLOWS]->(u2) }) +
                 toInteger(EXISTS { MATCH (u2)-[:FOLLOWS]->(u1) }) AS f

            OPTIONAL MATCH (u1)-[:RETWEETED]->(:Tweet)<-[:POSTED]-(u2)
            WITH u1, u2, f, count(*) AS rc_u12

            OPTIONAL MATCH (u2)-[:RETWEETED]->(:Tweet)<-[:POSTED]-(u1)
            WITH u1, u2, f, rc_u12, count(*) AS rc_u21

            WITH u1 AS source, u2 AS target, f, (rc_u12 + rc_u21) AS rc,
                 coalesce($w_follow, 1.0) AS wf,
                 coalesce($w_retweet, 1.0) AS wr
            WITH source, target, wf * f + wr * log10(1+rc)  AS weight
            WHERE weight >= coalesce($tau, 0.0)

            WITH gds.graph.project(
              $g,
              source, 
              target,
              {
                relationshipProperties: { weight: weight }
              },
              { undirectedRelationshipTypes: ['*'] }
            ) AS g RETURN g.graphName AS graphName, g.nodeCount AS nodeCount, g.relationshipCount AS relationshipCount
            """

        result = session.run(cypher, {
            "g": graph_name,
            "w_follow": float(w_follow),
            "w_retweet": float(w_retweet),
            "tau": float(tau),
        }).single()

        print(f"Undirected follow graph created successfully: "
              f"{result['graphName']} (nodes={result['nodeCount']}, rels={result['relationshipCount']})")

    @staticmethod
    def run_louvain(session, graph_name, max_iter=30):
        print("Running Louvain community detection")

        result = session.run("""
            CALL gds.louvain.write(
              $graph,
              {
                writeProperty: 'communityId',
                relationshipWeightProperty: 'weight',
                maxIterations: $maxIter
                //minCommunitySize: 2
              }
            )
            YIELD communityCount, modularity
            RETURN communityCount, modularity
        """, {
            "graph": graph_name,
            "maxIter": max_iter
        })

        print("Louvain algorithm completed")

        record = result.single()

        print(f"Communities found: {record['communityCount']}")
        print(f"Modularity: {record['modularity']:.4f}")

    @staticmethod
    def drop_graph_if_exists(session, graph_name):
        exists = session.run(f"""CALL gds.graph.exists('{graph_name}') YIELD exists RETURN exists""").single()["exists"]
        if exists:
            session.run(f"""CALL gds.graph.drop('{graph_name}') YIELD graphName RETURN graphName""").consume()

    @staticmethod
    def create_directed_follow_and_retweet_graph(
            session,
            graph_name='directedRetweetsFollowGraph',
            w_follow=1.0,
            w_retweet=1.0,
            tau=1.69
    ):
        print(f"Starting to create graph: {graph_name}")
        CommunitiesAndRankingJob.drop_graph_if_exists(session, graph_name)

        cypher = """
            MATCH (u1:User)-[:FOLLOWS]->(u2:User)
            WHERE coalesce(u1.isHub,false) = false
              AND coalesce(u2.isHub,false) = false

            WITH u1, u2,
                 1 + toInteger(EXISTS { MATCH (u2)-[:FOLLOWS]->(u1) }) AS f_dir

            OPTIONAL MATCH (u1)-[:RETWEETED]->(:Tweet)<-[:POSTED]-(u2)
            WITH u1 AS source, u2 AS target, f_dir, count(*) AS rc_u12,
                 toFloat($w_follow)  AS wf,
                 toFloat($w_retweet) AS wr,
                 toFloat($tau)       AS t

            WITH source, target, (wf * f_dir) + (wr * log(1 + rc_u12)) AS weight, t
            WHERE weight >= t

            WITH DISTINCT source, target, weight
            WITH gds.graph.project(
              $g,
              source, 
              target,
              {
                relationshipProperties: { weight: weight }
              }
            ) AS g
            RETURN g.graphName AS graphName,
                   g.nodeCount AS nodeCount,
                   g.relationshipCount AS relationshipCount
        """

        rec = session.run(cypher, {
            "g": graph_name,
            "w_follow": float(w_follow),
            "w_retweet": float(w_retweet),
            "tau": float(tau),
        }).single()

        print(f"Directed graph created: {rec['graphName']} (nodes={rec['nodeCount']}, rels={rec['relationshipCount']})")
        return rec

    @staticmethod
    def run_pagerank(session, graph_name):
        print("Running PageRank")

        result = session.run("""
            CALL gds.pageRank.write($g, {
                writeProperty: 'pagerankScore',
                relationshipWeightProperty: 'weight',
                maxIterations: 20,
                dampingFactor: 0.85
            })
            YIELD nodePropertiesWritten, ranIterations
        """, {"g": graph_name})

        print("PageRank algorithm completed")

        record = result.single()
        print(f"PageRank scores written to {record['nodePropertiesWritten']} nodes.")
        print(f"Iterations run: {record['ranIterations']}")

    @staticmethod
    def run_betweenness(session, graph_name):
        print("Running Betweenness Centrality")

        result = session.run("""
            CALL gds.betweenness.write($g, {
                writeProperty: 'betweenness',
                relationshipWeightProperty: 'weight'
            })
            YIELD nodePropertiesWritten
        """, {"g": graph_name})

        print("Betweenness Centrality algorithm completed")

        record = result.single()
        print(f"Betweenness Centrality scores written to {record['nodePropertiesWritten']} nodes.")

    @staticmethod
    def create_reverse_follow_and_retweet_graph(
            session,
            graph_name='reverseRetweetsFollowGraph',
            w_follow=1.0,
            w_retweet=1.0,
            tau=1.69
    ):
        print(f"Starting to create graph: {graph_name}")
        CommunitiesAndRankingJob.drop_graph_if_exists(session, graph_name)

        cypher = """
            MATCH (u1:User)-[:FOLLOWS]->(u2:User)
            WHERE coalesce(u1.isHub,false) = false
              AND coalesce(u2.isHub,false) = false

            WITH u1, u2,
                 1 + toInteger(EXISTS { MATCH (u2)-[:FOLLOWS]->(u1) }) AS f_dir

            OPTIONAL MATCH (u1)-[:RETWEETED]->(:Tweet)<-[:POSTED]-(u2)
            WITH u1 AS source, u2 AS target, f_dir, count(*) AS rc_u12,
                 toFloat($w_follow)  AS wf,
                 toFloat($w_retweet) AS wr,
                 toFloat($tau)       AS t

            WITH source, target, (wf * f_dir) + (wr * log10(1 + rc_u12)) AS weight, t
            WHERE weight >= t

            WITH DISTINCT source, target, weight
            WITH gds.graph.project(
              $g,
              target, 
              source,
              {
                relationshipProperties: { weight: weight }
              }
            ) AS g
            RETURN g.graphName AS graphName,
                   g.nodeCount AS nodeCount,
                   g.relationshipCount AS relationshipCount
        """

        rec = session.run(cypher, {
            "g": graph_name,
            "w_follow": float(w_follow),
            "w_retweet": float(w_retweet),
            "tau": float(tau),
        }).single()

        print(f"Directed graph created: {rec['graphName']} (nodes={rec['nodeCount']}, rels={rec['relationshipCount']})")
        return rec

    @staticmethod
    def run_closeness(session, graph_name):
        print("Running Closeness Centrality")

        result = session.run("""
            CALL gds.closeness.write($g, {
                    writeProperty: 'closeness'
                }
            )
            YIELD nodePropertiesWritten
        """, {"g": graph_name})

        print("Closeness Centrality algorithm completed")

        record = result.single()
        print(f"Closeness Centrality scores written to {record['nodePropertiesWritten']} nodes.")
