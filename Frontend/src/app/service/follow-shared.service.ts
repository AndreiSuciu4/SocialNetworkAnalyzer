import {Injectable} from '@angular/core';
import {Subject} from 'rxjs';
import {UserFollowed} from '../model/user';

@Injectable({ providedIn: 'root' })
export class FollowSharedService {
  private followerSubject = new Subject<UserFollowed>();

  follower$ = this.followerSubject.asObservable();

  sendData(follower: UserFollowed) {
    this.followerSubject.next(follower);
  }
}
