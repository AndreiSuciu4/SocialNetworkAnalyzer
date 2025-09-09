import {Component, OnInit} from '@angular/core';
import {FormsModule} from '@angular/forms';
import {ButtonModule} from 'primeng/button';
import {NgForOf, NgIf} from '@angular/common';
import {TweetService} from '../../service/tweet.service';
import {HttpErrorResponse} from '@angular/common/http';
import {MessageService} from 'primeng/api';
import {Post} from '../../model/tweet';
import {Profile} from '../../model/user';
import {CryptoService} from '../../service/crypto.service';
import {Router} from '@angular/router';
import {LoadingService} from '../../service/loading.service';

@Component({
  selector: 'app-content',
  imports: [
    FormsModule,
    ButtonModule,
    NgForOf,
    NgIf,
  ],
  templateUrl: './home-page.component.html',
  styleUrl: './home-page.component.css',
  standalone: true
})
export class HomePageComponent implements OnInit {
  tweetText = '';

  posts: Post[] = [];
  communityOffset: number = 0;
  globalOffset: number = -1;
  limit: number = 20;

  constructor(
    private tweetService: TweetService,
    private messageService: MessageService,
    private router: Router,
    private cryptoService: CryptoService,
    private loading: LoadingService
  ) {}

  ngOnInit() {
    this.loadTweets();
  }

  loadTweets() {
    if (this.globalOffset < 0) {
      this.loadCommunityTweetRecommendation();
    } else {
      this.loadGlobalTweetRecommendation();
    }
  }

  postTweet() {
    this.loading.show();
    if (this.tweetText.trim()) {
      this.tweetService.createTweet(this.tweetText).subscribe({
        next: () => {
          this.tweetText = '';
          this.messageService.add({ severity: 'success', summary: "Tweet added successfully!"});
          this.loading.hide();
        },
        error: (err: HttpErrorResponse) => {
          this.messageService.add({ severity: 'error', summary: err.message });
          this.loading.hide();
        }
      });
    }
  }

  generateTweet() {
    if (this.tweetText.trim()) {
      this.loading.show();
      this.tweetService.generateTweetText(this.tweetText).subscribe({
        next: (data) => {
          this.tweetText = data;
          this.loading.hide();
        },
        error: (err: HttpErrorResponse) => {
          this.messageService.add({ severity: 'error', summary: err.message });
          this.loading.hide();
        }
      });
    }
  }

  navigateToProfilePage(userId: number, username: string, fullname: string) {
    let profile = new Profile(userId, username, fullname);
    let encrypted = this.cryptoService.encryptObject(profile);

    this.router.navigate(['profile'], {queryParams: { data: encrypted }}).then();
  }

  retweet(post: Post) {
    this.loading.show();
    this.tweetService.createRetweet(post.id).subscribe({
      next: () =>{
        post.retweeted = true;
        this.loading.hide();
      },
      error: (err: HttpErrorResponse) => {
        this.messageService.add({ severity: 'error', summary: err.message });
        this.loading.hide();
      }
    });
  }

  deleteRetweet(post: Post) {
    this.loading.show();
    this.tweetService.deleteRetweet(post.id).subscribe({
      next: () =>{
        post.retweeted = false;
        this.loading.hide();
      },
      error: (err: HttpErrorResponse) => {
        this.messageService.add({ severity: 'error', summary: err.message });
        this.loading.hide();
      }
    });
  }

  private loadCommunityTweetRecommendation() {
    this.loading.show();
    this.tweetService.getCommunityTweetRecommendation(this.limit, this.communityOffset).subscribe({
      next: (data) => {
        this.posts = this.posts.concat(data || []);
        if (data.length == this.limit) {
          this.communityOffset += data.length;
        } else {
          this.globalOffset = 0;
          if (data.length == 0) {
            this.loadGlobalTweetRecommendation();
          }
        }
        this.loading.hide();
    },
    error: (err: HttpErrorResponse) => {
      this.messageService.add({ severity: 'error', summary: err.message });
      this.loading.hide();
    }
    });
  }

  private loadGlobalTweetRecommendation() {
    this.loading.show();
    this.tweetService.getGlobalTweetRecommendation(this.limit, this.globalOffset).subscribe({
      next: (data) => {
        this.posts = this.posts.concat(data || []);
        this.globalOffset += data.length;
        this.loading.hide();
      },
      error: (err: HttpErrorResponse) => {
        this.messageService.add({ severity: 'error', summary: err.message });
        this.loading.hide();
      }
    });
  }
}
