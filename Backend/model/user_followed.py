from model.user import User


class UserFollowed(User):
    def __init__(self, id, username, fullname, followed):
        User.__init__(self, id, username, fullname)
        self.__followed = followed

    def is_followed(self):
        return self.__followed

    def sef_is_followed(self, followed):
        self.__followed = followed

    def to_dict(self):
        return {
            "id": self._id,
            "username": self._username,
            "fullname": self._fullname,
            "followed": self.__followed
        }
