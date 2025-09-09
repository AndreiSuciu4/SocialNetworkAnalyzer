import {Component, OnInit} from '@angular/core';
import {NgForOf} from '@angular/common';
import {ButtonModule} from 'primeng/button';
import {Router} from '@angular/router';
import {UserService} from '../../../service/user.service';
import {Profile} from '../../../model/user';
import {CryptoService} from '../../../service/crypto.service';

@Component({
  selector: 'app-sidebar',
  imports: [
    NgForOf,
    ButtonModule
  ],
  templateUrl: './sidebar.component.html',
  styleUrl: './sidebar.component.css',
  standalone: true
})
export class SidebarComponent implements OnInit{
  menuItems = [
    { label: 'Home', icon: 'pi pi-home', page: 'home-page' },
    { label: 'Explore', icon: 'pi pi-compass', page: 'explore' },
    { label: 'Communities', icon: 'pi pi-sitemap', page: 'communities' },
    { label: 'Followers', icon: 'pi pi-users', page: 'following' },
    { label: 'Profile', icon: 'pi pi-user', page: 'profile' },
  ];

  username!: string;
  fullname!: string;
  id!: number;
  constructor(private router: Router,
              private userService: UserService,
              private cryptoService: CryptoService) {
  }

  ngOnInit(): void {
    let decodedToken = this.userService.getDecodedToken(sessionStorage.getItem("token")!);
    this.fullname = decodedToken["fullname"];
    this.username = decodedToken["username"];
    this.id = decodedToken["id"];
  }

  logout() {
    this.userService.logout();
    this.router.navigate(["login"]).then();
  }

  navigateTo(page: string) {
    if (page == 'profile') {
      this.navigateToProfilePage();
    } else {
      this.router.navigate([page]).then();
    }
  }

  private navigateToProfilePage() {
    let profile = new Profile(this.id, this.username, this.fullname);
    let encrypted = this.cryptoService.encryptObject(profile);

    this.router.navigate(['profile'], {
      queryParams: { data: encrypted }
    }).then();
  }
}
