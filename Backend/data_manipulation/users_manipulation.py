import bcrypt
from pymongo import MongoClient

from utils.constants import MongoDBConstants


def clean_usernames(input_file_name, output_file_name, max_number):
    seen = set()
    index = 0
    salt = bcrypt.gensalt(rounds=8)

    with open(input_file_name, "r", encoding="utf-8") as infile, \
            open(output_file_name, "w", encoding="utf-8") as outfile:

        for line in infile:
            parts = line.strip().split(";")

            if len(parts) == 3 and parts[2].strip().lower() == "correct":
                fullname = parts[0].strip()
                username = parts[1].strip()
                hashed_password = bcrypt.hashpw(username.encode("utf-8"), salt)

                if username not in seen:
                    seen.add(username)
                    outfile.write(f"{username},{fullname},{hashed_password}\n")
                    index += 1

                if index == max_number:
                    return


def update_users_from_mongo(input_file_name):
    client = MongoClient(MongoDBConstants.URL)
    db = client["twitter_db"]
    users_collection = db["users"]

    with open(input_file_name, "r", encoding="utf-8") as file:
        for user in users_collection.find():
            line = file.readline()
            if not line:
                break

            try:
                fullname, username, password = map(str.strip, line.strip().split(",", 2))
            except ValueError:
                continue

            users_collection.update_one(
                {"_id": user["_id"]},
                {"$set": {
                    "username": username,
                    "fullname": fullname,
                    "password": password
                }}
            )


def delete_some_users(limit):
    client = MongoClient(MongoDBConstants.URL)
    db = client["twitter_db"]
    collection = db["users"]

    total_docs = collection.count_documents({})
    to_delete = total_docs - limit

    if to_delete > 0:
        old_docs_cursor = collection.find({}, {"_id": 1}).sort("_id", 1).limit(to_delete)
        old_ids = [doc["_id"] for doc in old_docs_cursor]
        collection.delete_many({"_id": {"$in": old_ids}})


if __name__ == "__main__":
    # clean_usernames("../data/usernames.txt", "../data/clean_usernames.txt", 100000)
    # update_users_from_mongo("../data/clean_usernames.txt")
    # delete_some_users(100000)
    pass
