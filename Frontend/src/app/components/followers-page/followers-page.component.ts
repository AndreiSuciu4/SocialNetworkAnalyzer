import {Component, OnDestroy, OnInit} from '@angular/core';
import {TabViewModule} from 'primeng/tabview';
import {ListboxModule} from 'primeng/listbox';
import {ButtonModule} from 'primeng/button';
import {NgForOf, NgIf} from '@angular/common';
import {HttpErrorResponse} from '@angular/common/http';
import {UserService} from '../../service/user.service';
import {MessageService} from 'primeng/api';
import {finalize, forkJoin, Subscription} from 'rxjs';
import {Profile, UserFollowed} from '../../model/user';
import {Router} from '@angular/router';
import {CryptoService} from '../../service/crypto.service';
import {FollowSharedService} from '../../service/follow-shared.service';
import {LoadingService} from '../../service/loading.service';

@Component({
  selector: 'app-followers-content',
  imports: [
    TabViewModule,
    ListboxModule,
    ButtonModule,
    NgIf,
    NgForOf
  ],
  templateUrl: './followers-page.component.html',
  styleUrl: './followers-page.component.css',
  standalone: true
})
export class FollowersPageComponent implements OnInit, OnDestroy{
  followings!: UserFollowed[];

  followers!: UserFollowed[];
  private followerSubscription = new Subscription();

  constructor(private userService: UserService,
              private messageService: MessageService,
              private router: Router,
              private cryptoService: CryptoService,
              private sharedService: FollowSharedService,
              private loading: LoadingService) {
    this.loading.show();
  }

  ngOnInit() {
    this.getFollowersAndFollowings();

    this.followerSubscription = this.sharedService.follower$.subscribe(data => {
      let index = this.followings.findIndex(follower => follower.id === data.id);
      if(index > -1) {
        this.followings.splice(index, 1);
      } else {
        this.followings.push(data);
      }
    });
  }

  follow(user: UserFollowed) {
    this.loading.show();
    this.userService.follow(user.id).subscribe({
      next: () => {
        user.followed = true;
        this.followings.push(user);
        this.loading.hide();
      },
      error: (err: HttpErrorResponse) => {
        this.messageService.add({ severity: 'error', summary: err.message });
        this.loading.hide();
      }
    });
  }

  unfollow(user: UserFollowed) {
    this.loading.show();
    this.userService.unfollow(user.id).subscribe({
      next: () => {
        this.sharedService.sendData({ ...user, followed: false });

        let followingsIndex = this.followings.findIndex(follower => follower.id === user.id);
        this.followings.splice(followingsIndex, 1);

        let followersIndex = this.followers.findIndex(follower => follower.id === user.id && follower.followed);
        if(followersIndex > -1) {
          this.followers[followersIndex].followed = false;
        }
        this.loading.hide();
      },
      error: (err: HttpErrorResponse) => {
        this.messageService.add({ severity: 'error', summary: err.message });
        this.loading.hide();
      }
    });
  }

  navigateToProfilePage(userId: number, username: string, fullname: string) {
    let profile = new Profile(userId, username, fullname);
    let encrypted = this.cryptoService.encryptObject(profile);

    this.router.navigate(['profile'], {queryParams: { data: encrypted }}).then();
  }

  private getFollowersAndFollowings() {
    forkJoin({
      followers: this.userService.getFollowers(),
      following: this.userService.getFollowings()
    })
      .pipe(finalize(() => this.loading.hide()))
      .subscribe({
      next: ({followers, following}) => {
        this.followers = followers;
        this.followings = following;
      },
      error: (err: HttpErrorResponse) => {
        this.messageService.add({severity: 'error', summary: err.message});
      }
    });
  }

  ngOnDestroy() {
    this.followerSubscription.unsubscribe();
  }
}
