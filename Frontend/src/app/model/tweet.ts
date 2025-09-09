import {Profile} from './user';

export class Tweet {
  id!: number;
  text!: string;
  hashtags!: string[];
}

export class Post {
  id!: number;
  author!: Profile;
  content!: string;
  date!: string;
  retweeted!: boolean;
}

export class Repost extends Post {
  retweeter!: Profile;
  retweetDate!: string;
}
