export class User {
  id!: number;
  username!: string;
  password!: string;

  constructor(id: number, username: string, password: string) {
    this.id = id;
    this.username = username;
    this.password = password;
  }
}

export class UserFollowed {
  id!: number
  username!: string;
  fullname!: string;
  followed!: boolean

  constructor(id: number, username: string, fullname: string, followed: boolean) {
    this.id = id;
    this.username = username;
    this.fullname = fullname;
    this.followed = followed;
  }
}

export class Profile {
  id!: number
  username!: string;
  fullname!: string;

  constructor(id: number, username: string, fullname: string) {
    this.id = id;
    this.username = username;
    this.fullname = fullname;
  }
}

export class UserGraph {
  id!: string;
  username!: string;
  communityId!: number;
  isEgo!: boolean;
  neighborIds!: string[];
  metrics!: UserMetrics;
}

export class UserMetrics {
  communityId!: number;
  pagerankScore!: number;
  betweennessScore!: number;
  closenessScore!: number;
}
