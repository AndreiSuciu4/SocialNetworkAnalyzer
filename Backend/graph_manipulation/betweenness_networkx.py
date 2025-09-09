from neo4j import GraphDatabase
import networkx as nx
import pandas as pd
import time


def load_followed_graph(session):
    q = """
        CALL {
          MATCH (u:User)
          WITH id(u) AS id, coalesce(u.username, u.fullname, toString(id(u))) AS label
          ORDER BY id
          LIMIT 10000
          RETURN collect({id:id, label:label}) AS nodes, collect(id) AS ids
        }
        MATCH (f:User)-[:FOLLOWS]->(t:User)
        WHERE id(f) IN ids AND id(t) IN ids
        RETURN nodes, collect({src:id(f), dst:id(t)}) AS edges
        """
    rec = session.run(q).single()
    if rec is None:
        return nx.DiGraph()

    nodes = rec["nodes"]
    edges = rec["edges"]

    print(len(nodes))
    print(len(edges))

    G = nx.DiGraph()
    G.add_nodes_from((n["id"], {"label": n["label"]}) for n in nodes)
    G.add_edges_from((e["src"], e["dst"]) for e in edges)
    return G


def run_betweenness(G):
    start = time.time()
    scores = nx.betweenness_centrality(G)
    
    end = time.time()
    print(f"Process completed in {end - start:.2f} seconds.\n")

    top = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:20]
    top_df = pd.DataFrame([(n, G.nodes[n].get("label"), v) for n, v in top],
                          columns=["node_id_neo4j", "username_or_name", "betweenness"])
    print(top_df.to_string(index=False))


if __name__ == "__main__":
    driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "123456789"))
    print("Starting process")

    with driver.session(database="twitter") as session:
        G = load_followed_graph(session)
        run_betweenness(G)

    driver.close()
