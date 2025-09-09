class User:
    def __init__(self, id, username, fullname):
        self._id = id
        self._username = username
        self._fullname = fullname

    def get_id(self):
        return self._id

    def set_id(self, value):
        self._id = value

    def get_username(self):
        return self._username

    def set_username(self, value):
        self._username = value

    def get_fullname(self):
        return self._fullname

    def set_fullname(self, value):
        self._fullname = value

    def to_dict(self):
        return {
            "id": self._id,
            "username": self._username,
            "fullname": self._fullname
        }
