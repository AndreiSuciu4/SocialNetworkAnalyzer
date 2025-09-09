class Post:
    def __init__(self, id, author, content, date, retweeted):
        self._id = id
        self._author = author
        self._content = content
        self._date = date
        self._retweeted = retweeted

    def get_id(self):
        return self._id

    def set_id(self, id):
        self._id = id

    def get_author(self):
        return self._author

    def set_author(self, author):
        self._author = author

    def get_content(self):
        return self._content

    def set_content(self, content):
        self._content = content

    def get_date(self):
        return self._date

    def set_date(self, date):
        self._date = date

    def get_retweeted(self):
        return self._retweeted

    def set_retweeted(self, retweeted):
        self._retweeted = retweeted

    def to_dict(self):
        return {
            "id": self._id,
            "author": self._author.to_dict(),
            "content": self._content,
            "date": self._date[:19] if isinstance(self._date, str) else self._date.isoformat()[:19],
            "retweeted": self._retweeted
        }

    def to_dict_without_user(self):
        return {
            "id": self._id,
            "content": self._content,
            "date": self._date[:19]
        }
