from model.post import Post


class Repost(Post):
    def __init__(self, id, author, content, date, retweeted, retweeter, retweet_date):
        Post.__init__(self, id, author, content, date, retweeted)
        self.__retweeter = retweeter
        self.__retweet_date = retweet_date

    def get_retweeter(self):
        return self.__retweeter

    def set_id(self, retweeter):
        self.__retweeter = retweeter

    def get_retweet_date(self):
        return self.__retweet_date

    def set_retweet_date(self, retweet_date):
        self.__retweet_date = retweet_date

    def to_dict(self):
        return {
            'id': self._id,
            'author': self._author.to_dict(),
            'content': self._content,
            'date': self._date,
            'retweeted': self._retweeted,
            'retweeter': self.__retweeter.to_dict(),
            'retweetDate': self.__retweet_date if isinstance(self.__retweet_date, str) else self.__retweet_date.isoformat(),
        }
