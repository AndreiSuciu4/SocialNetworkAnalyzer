import { Injectable } from '@angular/core';
import {HttpClient, HttpHeaders} from '@angular/common/http';
import {Tweet} from '../model/tweet';
import {Observable} from 'rxjs';
import {Post, Repost} from '../model/tweet';
import {UserFollowed} from '../model/user';

@Injectable({
  providedIn: 'root'
})
export class TweetService {

  private baseUrl = "http://localhost:5001";
  private tweetPath = "/tweet";

  constructor(private httpClient: HttpClient) {
  }

  public createTweet(text: string): Observable<Tweet> {
    let url = this.baseUrl + this.tweetPath;

    let token = sessionStorage.getItem("token");
    const headers = new HttpHeaders().set('x-access-token', token || '');

    return this.httpClient.post<any>(url, {"text": text}, { headers });
  }

  public deleteTweet(tweetId: number) {
    let url = this.baseUrl + this.tweetPath + "?tweet-id=" + tweetId;

    let token = sessionStorage.getItem("token");
    const headers = new HttpHeaders()
      .set('x-access-token', token || '');

    return this.httpClient.delete(url, {headers});
  }

  public generateTweetText(query: string) {
    let url = this.baseUrl + this.tweetPath + "/text?query=" + query;

    let token = sessionStorage.getItem("token");
    const headers = new HttpHeaders()
      .set('x-access-token', token || '');

    return this.httpClient.get(url, {
      headers,
      responseType: 'text'
    });
  }

  public getCommunityTweetRecommendation(limit: number, offset: number) {
    let url = this.baseUrl + this.tweetPath + "/community-recommendation?limit=" + limit + "&offset=" + offset;

    let token = sessionStorage.getItem("token");
    const headers = new HttpHeaders()
      .set('x-access-token', token || '');

    return this.httpClient.get<Post[]>(url, {
      headers});
  }

  public getGlobalTweetRecommendation(limit: number, offset: number) {
    let url = this.baseUrl + this.tweetPath + "/global-recommendation?limit=" + limit + "&offset=" + offset;

    let token = sessionStorage.getItem("token");
    const headers = new HttpHeaders()
      .set('x-access-token', token || '');

    return this.httpClient.get<Post[]>(url, {
      headers});
  }

  public createRetweet(tweetId: number) {
    let url = this.baseUrl + this.tweetPath + "/retweet?tweet-id=" + tweetId;

    let token = sessionStorage.getItem("token");
    const headers = new HttpHeaders()
      .set('x-access-token', token || '');

    return this.httpClient.post(url, null, {headers});
  }

  public deleteRetweet(tweetId: number) {
    let url = this.baseUrl + this.tweetPath + "/retweet?tweet-id=" + tweetId;

    let token = sessionStorage.getItem("token");
    const headers = new HttpHeaders()
      .set('x-access-token', token || '');

    return this.httpClient.delete(url, {headers});
  }

  public getFollowersRecommendation() {
    let url = this.baseUrl + "/followers/recommendation";

    let token = sessionStorage.getItem("token");
    const headers = new HttpHeaders()
      .set('x-access-token', token || '');

    return this.httpClient.get<UserFollowed[]>(url, {headers});
  }

  public getHashtagsRecommendation() {
    let url = this.baseUrl + "/hashtags/recommendation?top-k=3";

    let token = sessionStorage.getItem("token");
    const headers = new HttpHeaders()
      .set('x-access-token', token || '');

    return this.httpClient.get<any>(url, {headers,
      observe: 'response'});
  }

  public getTweetsForUser(userId: number) {
    let url = this.baseUrl + "/tweets?user-id=" + userId;

    let token = sessionStorage.getItem("token");
    const headers = new HttpHeaders()
      .set('x-access-token', token || '');

    return this.httpClient.get<Post[]>(url, {headers});
  }

  public getRetweetsForUser(userId: number) {
    let url = this.baseUrl + "/retweets?user-id=" + userId;

    let token = sessionStorage.getItem("token");
    const headers = new HttpHeaders()
      .set('x-access-token', token || '');

    return this.httpClient.get<Repost[]>(url, {headers});
  }

  public searchTweets(query: string) {
    let url = this.baseUrl + "/tweets/search?query=" + query;

    let token = sessionStorage.getItem("token");
    const headers = new HttpHeaders()
      .set('x-access-token', token || '');

    return this.httpClient.get<Post[]>(url, {headers});
  }
}
