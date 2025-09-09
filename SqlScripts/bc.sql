CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pgrouting;

WITH
t0 AS (SELECT clock_timestamp() AS start_ts),

bc AS MATERIALIZED (
  SELECT *
  FROM pgr_betweennessCentrality(
    $$
      SELECT
        e.follower_id::bigint AS source,
        e.followed_id::bigint AS target,
        1.0::float8           AS cost,
        -1.0::float8          AS reverse_cost
      FROM (
        SELECT follower_id, followed_id
        FROM user_followers
      ) AS e
    $$,
    true
  )
)

SELECT
  bc.vid                      AS user_id,
  COALESCE(u.username, u.fullname, bc.vid::text) AS label,
  bc.centrality              AS betweenness,
  (clock_timestamp() - (SELECT start_ts FROM t0)) AS runtime
FROM bc
LEFT JOIN users u ON u.id = bc.vid
ORDER BY bc.centrality DESC
LIMIT 20;