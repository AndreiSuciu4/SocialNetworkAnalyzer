from neo4j import GraphDatabase
import time


def create_directed_follow_graph_no_filter(session, graph_name="directedFollowGraph"):
    print(f"Starting to create graph: {graph_name}")
    drop_graph_if_exists(session, graph_name)

    cypher = """
        CALL {
          MATCH (u:User)
          WITH id(u) AS id
          ORDER BY id
          LIMIT 10000
          RETURN collect(id) AS ids
        }
    
        CALL gds.graph.project.cypher(
          $g,
          'UNWIND $ids AS id RETURN id AS id',
          '
          MATCH (u1:User)-[:FOLLOWS]->(u2:User)
          WHERE id(u1) IN $ids AND id(u2) IN $ids
            AND id(u1) <> id(u2)
          RETURN id(u1) AS source, id(u2) AS target
          ',
          { parameters: { ids: ids } }
        )
        YIELD graphName, nodeCount, relationshipCount
        RETURN graphName, nodeCount, relationshipCount
    """

    rec = session.run(cypher, {"g": graph_name}).single()

    print(f"Directed follow graph created successfully: "
          f"{rec['graphName']} (nodes={rec['nodeCount']}, rels={rec['relationshipCount']})")
    return rec


def create_undirected_follow_graph_no_filter(session, graph_name="undirectedFollowGraph"):
    print(f"Starting to create graph: {graph_name}")
    drop_graph_if_exists(session, graph_name)

    result = session.run("""
            MATCH (u1:User)-[:FOLLOWS]->(u2:User)
            WHERE NOT (u2)-[:FOLLOWS]->(u1) OR id(u1) < id(u2)
            WITH gds.graph.project(
                $g, 
                u1, 
                u2, 
                {}, 
                { undirectedRelationshipTypes: ['*'] }
            ) AS g
            RETURN g.graphName AS graphName, g.nodeCount AS nodeCount, g.relationshipCount AS relationshipCount
        """, {"g": graph_name}).single()

    print(f"Undirected follow graph created successfully: "
          f"{result['graphName']} (nodes={result['nodeCount']}, rels={result['relationshipCount']})")


def create_undirected_follow_graph_excluding_hubs(session, graph_name="undirectedFollowGraph"):
    print(f"Starting to create graph: {graph_name}")
    drop_graph_if_exists(session, graph_name)

    result = session.run("""
        MATCH (u1:User)-[:FOLLOWS]->(u2:User)
        WHERE coalesce(u1.isHub, false) = false
              AND coalesce(u2.isHub, false) = false
        AND (NOT (u2)-[:FOLLOWS]->(u1) OR id(u1) < id(u2))
        WITH gds.graph.project(
            $g,
            u1, 
            u2,
            {},
            { undirectedRelationshipTypes: ['*'] }
        ) AS g RETURN g.graphName AS graphName, g.nodeCount AS nodeCount, g.relationshipCount AS relationshipCount
    """, {"g": graph_name}).single()

    print(f"Undirected follow graph created successfully: "
          f"{result['graphName']} (nodes={result['nodeCount']}, rels={result['relationshipCount']})")


def create_undirected_follow_graph_excluding_hubs_and_low_degree(session, graph_name="undirectedFollowGraph"):
    print(f"Starting to create graph: {graph_name}")
    drop_graph_if_exists(session, graph_name)

    result = session.run("""
        MATCH (u1:User)-[:FOLLOWS]->(u2:User)
        WHERE coalesce(u1.isHub, false) = false
          AND coalesce(u2.isHub, false) = false
          AND coalesce(u1.lowDegree, false) = false
          AND coalesce(u2.lowDegree, false) = false
          AND (NOT (u2)-[:FOLLOWS]->(u1) OR id(u1) < id(u2))
        WITH gds.graph.project(
            $g,
            u1, 
            u2,
            {},
            { undirectedRelationshipTypes: ['*'] }
        ) AS g RETURN g.graphName AS graphName, g.nodeCount AS nodeCount, g.relationshipCount AS relationshipCount
    """, {"g": graph_name}).single()

    print(f"Undirected follow graph created successfully: "
          f"{result['graphName']} (nodes={result['nodeCount']}, rels={result['relationshipCount']})")


def create_undirected_mutual_follow_graph_excluding_hubs(session, graph_name="undirectedFollowGraph"):
    print(f"Starting to create graph: {graph_name}")
    drop_graph_if_exists(session, graph_name)

    result = session.run("""
        MATCH (u1:User)-[:FOLLOWS]->(u2:User)
        WHERE coalesce(u1.isHub, false) = false
          AND coalesce(u2.isHub, false) = false
          AND (u2)-[:FOLLOWS]->(u1) 
          AND id(u1) < id(u2)
        WITH gds.graph.project(
            $g,
            u1, 
            u2,
            {},
            { undirectedRelationshipTypes: ['*'] }
        ) AS g RETURN g.graphName AS graphName, g.nodeCount AS nodeCount, g.relationshipCount AS relationshipCount
    """, {"g": graph_name}).single()

    print(f"Undirected follow graph created successfully: "
          f"{result['graphName']} (nodes={result['nodeCount']}, rels={result['relationshipCount']})")


def create_undirected_follow_and_retweet_graph(
    session,
    graph_name='undirectedRetweetsFollowGraph',
    w_follow=1.0,
    w_retweet=1.0,
    tau=1.68,
):
    print(f"Starting to create graph: {graph_name}")
    drop_graph_if_exists(session, graph_name)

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


def create_directed_follow_and_retweet_graph(
    session,
    graph_name='directedRetweetsFollowGraph',
    w_follow=1.0,
    w_retweet=1.0,
    tau=1.69
):
    print(f"Starting to create graph: {graph_name}")
    drop_graph_if_exists(session, graph_name)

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


def create_reverse_follow_and_retweet_graph(
    session,
    graph_name='reverseRetweetsFollowGraph',
    w_follow=1.0,
    w_retweet=1.0,
    tau=1.69
):
    print(f"Starting to create graph: {graph_name}")
    drop_graph_if_exists(session, graph_name)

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


def drop_graph_if_exists(session, graph_name):
    exists = session.run(f"""CALL gds.graph.exists('{graph_name}') YIELD exists RETURN exists""").single()["exists"]
    if exists:
        session.run(f"""CALL gds.graph.drop('{graph_name}') YIELD graphName RETURN graphName""").consume()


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


def run_leiden(session, graph_name):

    print(f"Running Leiden on {graph_name}")

    result = session.run("""
            CALL gds.leiden.write($g, {
              relationshipWeightProperty: 'weight',
              gamma: 0.8,
              writeProperty: 'communityId'
            })
            YIELD communityCount, modularity
            RETURN communityCount, modularity
        """, {"g": graph_name})

    print("Leiden algorithm completed")

    record = result.single()
    print(f"Communities found: {record['communityCount']}")
    print(f"Modularity: {record['modularity']:.4f}")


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


def run_betweenness_without_weight(session, graph_name):
    print("Running Betweenness Centrality")

    result = session.run("""
           CALL gds.betweenness.stats($g)
           YIELD centralityDistribution AS dist, computeMillis
           RETURN computeMillis  AS compute_ms,
                  dist.min       AS min,
                  dist.max       AS max,
                  dist.mean      AS mean,
                  dist.stdDev    AS stddev
       """, {"g": graph_name}).single()

    print("Betweenness Centrality algorithm completed")

    return result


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


if __name__ == "__main__":
    driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "123456789"))
    print("Starting process")
    start = time.time()

    with driver.session(database="twitter") as session:
        # create_undirected_follow_graph_no_filter(session)
        # create_undirected_follow_graph_excluding_hubs(session)
        # create_undirected_follow_graph_excluding_hubs_and_low_degree(session)
        # create_undirected_mutual_follow_graph_excluding_hubs(session)
        # create_undirected_follow_and_retweet_graph(session)
        # run_louvain(session, "undirectedRetweetsFollowGraph")
        # run_leiden(session, "undirectedRetweetsFollowGraph")

        # create_directed_follow_and_retweet_graph(session)
        # run_pagerank(session, 'directedRetweetsFollowGraph')
        # run_betweenness(session, 'directedRetweetsFollowGraph')
        # create_reverse_follow_and_retweet_graph(session)
        # run_closeness(session, 'reverseRetweetsFollowGraph')

        # create_directed_follow_graph_no_filter(session)
        # run_betweenness_without_weight(session, "directedFollowGraph")
        # top = session.run("""
        #             WITH $prop AS prop
        #             MATCH (u:User)
        #             WHERE u[prop] IS NOT NULL
        #             WITH u[prop] AS communityId
        #             RETURN communityId, count(*) AS size
        #             ORDER BY size DESC
        #             LIMIT 10
        #         """, {"prop": 'communityId'}).data()
        #
        # if top:
        #     print("Top 10 communities by size:")
        #     for row in top:
        #         print(f" - community {row['communityId']}: {row['size']} nodes")
        pass

    end = time.time()
    print(f"Process completed in {end - start:.2f} seconds.\n")

    driver.close()
