import {Component, OnDestroy, OnInit} from '@angular/core';
import {FormsModule} from '@angular/forms';
import {NgForOf, NgIf} from '@angular/common';
import {ButtonModule} from 'primeng/button';
import {TweetService} from '../../../service/tweet.service';
import {HttpErrorResponse} from '@angular/common/http';
import {MessageService} from 'primeng/api';
import {UserService} from '../../../service/user.service';
import {Router} from '@angular/router';
import {CryptoService} from '../../../service/crypto.service';
import {Profile, UserFollowed} from '../../../model/user';
import {FollowSharedService} from '../../../service/follow-shared.service';
import {finalize, forkJoin, Subscription} from 'rxjs';
import {LoadingService} from '../../../service/loading.service';

@Component({
  selector: 'app-recommendations',
  imports: [
    FormsModule,
    NgForOf,
    ButtonModule,
    NgIf
  ],
  templateUrl: './recommendations.component.html',
  styleUrl: './recommendations.component.css',
  standalone: true
})
export class RecommendationsComponent implements OnInit, OnDestroy{

  recommendedFollowers!: UserFollowed[];
  private followerSubscription = new Subscription();

  recommendedHashtags!: string[];

  constructor(private tweetService: TweetService,
              private userService: UserService,
              private messageService: MessageService,
              private router: Router,
              private cryptoService: CryptoService,
              private followSharedService: FollowSharedService,
              private loading: LoadingService) {
  }

  ngOnInit() {
    this.loadRecommendations();

    this.followerSubscription = this.followSharedService.follower$.subscribe(data => {
      let index = this.recommendedFollowers.findIndex(follower => follower.id === data.id);
      if(index > -1) {
        this.recommendedFollowers[index].followed = data.followed;
      }
    });
  }

  private loadRecommendations() {
    this.loading.show();

    forkJoin({
      followers: this.tweetService.getFollowersRecommendation(),
      hashtagsResp: this.tweetService.getHashtagsRecommendation()
    })
      .pipe(finalize(() => this.loading.hide()))
      .subscribe({
        next: ({ followers, hashtagsResp }) => {
          this.recommendedFollowers = followers;
          this.recommendedHashtags = hashtagsResp?.body?.hashtags ?? [];
        },
        error: (err: HttpErrorResponse) => {
          this.messageService.add({ severity: 'error', summary: err.message });
        }
      });
  }

  follow(user: UserFollowed) {
    this.loading.show();
    this.userService.follow(user.id).subscribe({
      next: () => {
        user.followed = true;
        this.followSharedService.sendData(user);
        this.loading.hide();
      },
      error: (err: HttpErrorResponse) => {
        this.messageService.add({ severity: 'error', summary: err.message });
        this.loading.hide();
      }
    });
  }

  unfollow(user: UserFollowed ) {
    this.loading.show();
    this.userService.unfollow(user.id).subscribe({
      next: () => {
        user.followed = false;
        this.followSharedService.sendData(user);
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

  ngOnDestroy() {
    this.followerSubscription.unsubscribe();
  }
}
