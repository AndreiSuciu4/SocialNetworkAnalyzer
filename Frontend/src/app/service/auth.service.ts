import { jwtDecode } from "jwt-decode";
import {Injectable} from '@angular/core';
import {Profile} from '../model/user';

@Injectable({
  providedIn: 'root'
})
export class AuthService {
  getUserId() {
    const token = sessionStorage.getItem("token");

    try {
      const decoded = jwtDecode<Profile>(token!);
      return decoded.id;
    } catch (err) {
      return 0;
    }
  }
}
