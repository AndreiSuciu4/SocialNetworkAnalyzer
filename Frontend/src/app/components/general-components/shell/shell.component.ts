import { Component } from '@angular/core';
import {SidebarComponent} from '../sidebar/sidebar.component';
import {RouterOutlet} from '@angular/router';
import {RecommendationsComponent} from '../recommendations/recommendations.component';

@Component({
  selector: 'app-shell',
  imports: [
    SidebarComponent,
    RouterOutlet,
    RecommendationsComponent
  ],
  templateUrl: './shell.component.html',
  styleUrl: './shell.component.css',
  standalone: true
})
export class ShellComponent {

}
