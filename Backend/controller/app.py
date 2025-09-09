from flask import Flask
from flask_cors import CORS
from neo4j import GraphDatabase

from business.tweet_service import TweetService
from business.user_service import UserService
from controller.tweet_controller import TweetController
from controller.user_controller import UserController
from persistence.tweet_repository import TweetRepository
from persistence.user_repository import UserRepository
from scheduler.communities_ranking_scheduler import CommunitiesAndRankingJob
from utils.constants import FlaskConstants
from utils.constants import Neo4JConstants
from utils.twitter_generator import TweetGenerator

if __name__ == "__main__":
    app = Flask(__name__)
    app.config['SECRET_KEY'] = FlaskConstants.SECRET_KEY
    CORS(app)

    driver = GraphDatabase.driver(Neo4JConstants.URL, auth=(Neo4JConstants.USER, Neo4JConstants.PASSWORD))
    driver.verify_connectivity()
    user_repository = UserRepository(driver)
    tweet_repository = TweetRepository(driver)

    tweet_generator = TweetGenerator()

    user_service = UserService(user_repository)
    tweet_service = TweetService(tweet_repository, tweet_generator)

    UserController(app, user_service)
    TweetController(app, user_service, tweet_service)

    communities_ranking_job = CommunitiesAndRankingJob(driver)
    communities_ranking_job.start()

    app.run(port=FlaskConstants.PORT)
