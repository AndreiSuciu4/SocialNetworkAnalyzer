import { Routes } from '@angular/router';
import {LoginPageComponent} from './components/login-page/login-page.component';
import {RegisterPageComponent} from './components/register-page/register-page.component';
import {AuthGuard} from './service/auth.guard';
import {CommunitiesPageComponent} from './components/communities/communities-page/communities-page.component';
import {ShellComponent} from './components/general-components/shell/shell.component';
import {HomePageComponent} from './components/home-page/home-page.component';
import {FollowersPageComponent} from './components/followers-page/followers-page.component';
import {ProfilePageComponent} from './components/profile-page/profile-page.component';
import {ExplorePageComponent} from './components/explore-page/explore-page.component';

export const routes: Routes = [
  {path: 'login', component: LoginPageComponent},
  {path: 'register', component: RegisterPageComponent},
  {
    path: '',
    component: ShellComponent,
    canActivate: [AuthGuard],
    children: [
      { path: '', redirectTo: 'home-page', pathMatch: 'full' },
      { path: 'home-page', component: HomePageComponent },
      { path: 'following', component: FollowersPageComponent },
      { path: 'profile', component: ProfilePageComponent },
      { path: 'explore', component: ExplorePageComponent },
    ],
  },
  {path: 'communities', component: CommunitiesPageComponent, canActivate: [AuthGuard]},
  {path: "**", redirectTo: 'login'}
];
