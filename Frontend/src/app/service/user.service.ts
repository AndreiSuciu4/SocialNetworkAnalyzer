import { Injectable } from '@angular/core';
import {HttpClient, HttpHeaders} from '@angular/common/http';
import {User, UserFollowed, UserGraph} from '../model/user';
import { jwtDecode } from "jwt-decode";

@Injectable({
  providedIn: 'root',
})
export class UserService {

  private baseUrl = "http://localhost:5001";

  constructor(private httpClient: HttpClient) { }

  public authenticate(user: User) {
    let url = this.baseUrl + "/user/login";
    return this.httpClient.post<any>(url, user, {
      headers: {'Content-type': "application/json"},
      observe: 'response'
    });
  }

  public register(user: User) {
    let url = this.baseUrl + "/user/register";
    return this.httpClient.post<any>(url, user, {
      headers: {'Content-type': "application/json"},
      observe: 'response'
    });
  }

  public logout() {
    sessionStorage.removeItem("token");
  }

  public follow(followeeId: number) {
    let url = this.baseUrl + "/user/follow?followee-id=" + followeeId;

    let token = sessionStorage.getItem("token");
    const headers = new HttpHeaders()
      .set('x-access-token', token || '');

    return this.httpClient.post<any>(url, null, {headers});
  }

  public unfollow(followeeId: number) {
    let url = this.baseUrl + "/user/follow?followee-id=" + followeeId;

    let token = sessionStorage.getItem("token");
    const headers = new HttpHeaders()
      .set('x-access-token', token || '');

    return this.httpClient.delete<any>(url, {headers});
  }

  public getFollowers() {
    let url = this.baseUrl + "/followers";

    let token = sessionStorage.getItem("token");
    const headers = new HttpHeaders()
      .set('x-access-token', token || '');

    return this.httpClient.get<UserFollowed[]>(url, {headers});
  }

  public getFollowings() {
    let url = this.baseUrl + "/followings";

    let token = sessionStorage.getItem("token");
    const headers = new HttpHeaders()
      .set('x-access-token', token || '');

    return this.httpClient.get<UserFollowed[]>(url, {headers});
  }

  public searchUsers(query: string) {
    let url = this.baseUrl + "/user/search?query=" + query;

    let token = sessionStorage.getItem("token");
    const headers = new HttpHeaders()
      .set('x-access-token', token || '');

    return this.httpClient.get<UserFollowed[]>(url, {headers});
  }

  public getCommunityGraph() {
    let url = this.baseUrl + "/community-graph";

    let token = sessionStorage.getItem("token");
    const headers = new HttpHeaders()
      .set('x-access-token', token || '');

    return this.httpClient.get<UserGraph[]>(url, {headers});
  }

  public getDecodedToken(token: string): any {
    try{
      return jwtDecode(token)
    } catch (Error) {
      return  null;
    }
  }
}
