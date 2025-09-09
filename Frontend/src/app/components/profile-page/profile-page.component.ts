import {Component, OnInit, ViewEncapsulation} from '@angular/core';
import {ActivatedRoute} from '@angular/router';
import {CryptoService} from '../../service/crypto.service';
import {Profile} from '../../model/user';
import {MenuItem, MessageService} from 'primeng/api';
import {HttpErrorResponse} from '@angular/common/http';
import {CardModule} from 'primeng/card';
import {TabViewModule} from 'primeng/tabview';
import {ButtonModule} from 'primeng/button';
import {NgForOf, NgIf} from '@angular/common';
import {TabMenuModule} from 'primeng/tabmenu';
import {Post, Repost} from '../../model/tweet';
import {TweetService} from '../../service/tweet.service';
import {finalize, forkJoin} from 'rxjs';
import {AuthService} from '../../service/auth.service';
import {LoadingService} from '../../service/loading.service';

@Component({
  selector: 'app-profile-content',
  imports: [
    CardModule,
    TabViewModule,
    ButtonModule,
    NgForOf,
    TabMenuModule,
    NgIf
  ],
  templateUrl: './profile-page.component.html',
  styleUrl: './profile-page.component.css',
  standalone: true,
  encapsulation: ViewEncapsulation.None
})
export class ProfilePageComponent implements OnInit {

  profile!: Profile;
  isCurrentUser: boolean = false;

  tabs: MenuItem[] = [
    { label: 'Posts' },
    { label: 'Retweets' }
  ];
  activeTab: MenuItem = this.tabs[0];

  posts!: Post[];
  reposts!: Repost[];

  constructor(private route: ActivatedRoute,
              private crypto: CryptoService,
              private messageService: MessageService,
              private tweetService: TweetService,
              private authSerice: AuthService,
              private loading: LoadingService) {
    this.loading.show();
  }

  ngOnInit() {
    this.route.queryParams.subscribe({
      next: (params) => {
        const encryptedData = params['data'];
        if (encryptedData) {
          this.profile = this.crypto.decryptObject(encryptedData);
          this.fetchPostsAndReposts();
          this.isCurrentUser = this.profile.id === this.authSerice.getUserId();
        }
      },
      error: (err: HttpErrorResponse) => {
        this.messageService.add({ severity: 'error', summary: err.message });
        this.loading.hide();
      }
    });
  }

  deleteRetweet(tweetId:number) {
    this.loading.show();
    this.tweetService.deleteRetweet(tweetId).subscribe({
      next: () =>{
        let index = this.reposts.findIndex(post => post.id === tweetId);
        this.reposts.splice(index, 1);
        this.loading.hide();
      },
      error: (err: HttpErrorResponse) => {
        this.messageService.add({ severity: 'error', summary: err.message });
        this.loading.hide();
      }
    });
  }

  deleteTweet(tweetId: number) {
    this.loading.show();
    this.tweetService.deleteTweet(tweetId).subscribe({
      next: () =>{
        let index = this.posts.findIndex(post => post.id === tweetId);
        this.posts.splice(index, 1);
        this.loading.hide();
      },
      error: (err: HttpErrorResponse) => {
        this.messageService.add({ severity: 'error', summary: err.message });
        this.loading.hide();
      }
    });
  }

  private fetchPostsAndReposts() {
    forkJoin({
      posts: this.tweetService.getTweetsForUser(this.profile.id),
      reposts: this.tweetService.getRetweetsForUser(this.profile.id)
    })
      .pipe(finalize(() => this.loading.hide()))
      .subscribe({
      next: ({posts, reposts}) => {
       this.posts = posts;
       this.reposts = reposts;
      },
      error: (err: HttpErrorResponse) => {
        this.messageService.add({severity: 'error', summary: err.message});
      }
    });
  }

}
