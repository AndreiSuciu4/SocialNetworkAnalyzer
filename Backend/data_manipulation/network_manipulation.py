from pymongo import MongoClient

from utils.constants import MongoDBConstants

client = MongoClient(MongoDBConstants.URL)
db = client["twitter_db"]


def convert_network_ids_to_int():
    network_col = db["network"]

    for doc in network_col.find({}, {"_id": 1}):
        str_id = doc["_id"]
        try:
            int_id = int(str_id)

            data = network_col.find_one({"_id": str_id})
            data["_id"] = int_id

            network_col.insert_one(data)
            network_col.delete_one({"_id": str_id})
        except (ValueError, TypeError):
            continue


def convert_followers_strings_to_int():
    network_col = db["network"]

    for doc in network_col.find({}, {"_id": 1, "followers": 1}):
        followers = doc.get("followers", [])
        if not followers or not isinstance(followers, list):
            continue

        new_followers = []
        changed = False

        for follower_id in followers:
            try:
                new_id = int(follower_id)
                new_followers.append(new_id)
                if new_id != follower_id:
                    changed = True
            except (ValueError, TypeError):
                new_followers.append(follower_id)

        if changed:
            network_col.update_one(
                {"_id": doc["_id"]},
                {"$set": {"followers": new_followers}}
            )


def delete_network_docs_not_in_users():
    network_col = db["network"]
    users_col = db["users"]

    valid_user_ids = {doc["_id"] for doc in users_col.find({}, {"_id": 1})}

    network_col.delete_many({
        "_id": {"$nin": list(valid_user_ids)}
    })


def clean_invalid_followers():
    network_col = db["network"]
    users_col = db["users"]

    valid_user_ids = set(doc["_id"] for doc in users_col.find({}, {"_id": 1}))

    for doc in network_col.find({}, {"_id": 1, "followers": 1}):
        followers = doc.get("followers", [])
        if not isinstance(followers, list):
            continue

        cleaned_followers = [f for f in followers if f in valid_user_ids]

        if len(cleaned_followers) != len(followers):
            network_col.update_one(
                {"_id": doc["_id"]},
                {"$set": {"followers": cleaned_followers}}
            )


def remove_own_id_from_followers():
    network_col = db["network"]

    for doc in network_col.find({}, {"_id": 1, "followers": 1}):
        doc_id = doc["_id"]
        followers = doc.get("followers", [])

        if doc_id in followers:
            network_col.update_one(
                {"_id": doc_id},
                {"$pull": {"followers": doc_id}}
            )


if __name__ == "__main__":
    # convert_network_ids_to_int()
    # convert_followers_strings_to_int()
    # delete_network_docs_not_in_users()
    # clean_invalid_followers()
    # remove_own_id_from_followers()
    pass
