import {Component, OnDestroy, OnInit} from '@angular/core';
import {InputTextModule} from 'primeng/inputtext';
import {FormsModule} from '@angular/forms';
import {NgForOf, NgIf} from '@angular/common';
import {ButtonModule} from 'primeng/button';
import {HttpErrorResponse} from '@angular/common/http';
import {TweetService} from '../../service/tweet.service';
import {UserService} from '../../service/user.service';
import {MessageService} from 'primeng/api';
import {Router} from '@angular/router';
import {CryptoService} from '../../service/crypto.service';
import {Profile, UserFollowed} from '../../model/user';
import {Post} from '../../model/tweet';
import {LoadingService} from '../../service/loading.service';
import {
  catchError,
  debounceTime,
  distinctUntilChanged,
  filter,
  finalize,
  forkJoin,
  map,
  of,
  Subject,
  switchMap, takeUntil,
} from 'rxjs';

@Component({
  selector: 'app-explore-content',
  imports: [
    InputTextModule,
    FormsModule,
    NgForOf,
    NgIf,
    ButtonModule
  ],
  templateUrl: './explore-page.component.html',
  styleUrl: './explore-page.component.css',
  standalone: true
})
export class ExplorePageComponent implements OnInit, OnDestroy{
  users!: UserFollowed[];
  posts!: Post[];

  private search$ = new Subject<string>();
  private destroy$ = new Subject<void>();
  query!: string;
  constructor(private tweetService: TweetService,
              private userService: UserService,
              private messageService: MessageService,
              private router: Router,
              private cryptoService: CryptoService,
              private loading: LoadingService) {
  }

  ngOnInit(): void {
    this.initSearchBar();
  }

  private initSearchBar() {
    this.search$
      .pipe(
        map(v => v.trim()),
        filter(v => v.length >= 3),
        debounceTime(2000),
        distinctUntilChanged(),
        switchMap(q => this.loadSearchedUsersAndTweets(q)
          .pipe(
            catchError(err => {
              this.messageService.add({severity: 'error', summary: err?.message});
              return of({followers: [], tweets: []});
            })
          )
        ),
        takeUntil(this.destroy$)
      )
      .subscribe(({followers, tweets}) => {
          this.users = followers;
          this.posts = tweets;
        }
      );
  }

  onSearchChange() {
    this.search$.next(this.query ?? '');
  }

  follow(user: UserFollowed) {
    this.loading.show();
    this.userService.follow(user.id).subscribe({
      next: () => {
        user.followed = true;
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
        user.followed = false;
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

  private loadSearchedUsersAndTweets(query: string) {
    this.loading.show();

    return forkJoin({
      followers: this.userService.searchUsers(query).pipe(
        catchError(() => of([]))
      ),
      tweets: this.tweetService.searchTweets(query).pipe(
        catchError(() => of([]))
      )
    }).pipe(
      finalize(() => this.loading.hide())
    );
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

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
  }
}
