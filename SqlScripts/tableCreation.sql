CREATE TABLE users(
	id BIGINT PRIMARY KEY,
    username TEXT NOT NULL,
    fullname TEXT,
    password TEXT
);

CREATE TABLE user_followers (
	follower_id BIGINT NOT NULL,
    followed_id BIGINT NOT NULL,
    PRIMARY KEY (followed_id, follower_id),
    FOREIGN KEY (followed_id) REFERENCES users(id),
    FOREIGN KEY (follower_id) REFERENCES users(id),
    CONSTRAINT chk_no_self_follow CHECK (followed_id <> follower_id)
);

CREATE TABLE tweets (
    id BIGINT PRIMARY KEY,
    user_id BIGINT NOT NULL,
    text TEXT,
    date TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE retweets (
    user_id BIGINT NOT NULL,
    tweet_id BIGINT NOT NULL,
    date TIMESTAMP,
    PRIMARY KEY (user_id, tweet_id),
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (tweet_id) REFERENCES tweets(id)
);

select * from user_followers