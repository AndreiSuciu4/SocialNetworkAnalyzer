import {Component} from '@angular/core';
import {CommunitiesContentComponent} from '../communities-content/communities-content.component';
import {SidebarComponent} from '../../general-components/sidebar/sidebar.component';

@Component({
  selector: 'app-communities-page',
  imports: [
    CommunitiesContentComponent,
    SidebarComponent
  ],
  templateUrl: './communities-page.component.html',
  styleUrl: './communities-page.component.css',
  standalone: true
})
export class CommunitiesPageComponent {
}
