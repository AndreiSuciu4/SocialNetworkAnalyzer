import {Component, EventEmitter, Input, Output} from '@angular/core';
import {UserMetrics} from '../../../model/user';
import {DialogModule} from 'primeng/dialog';
import {NgIf} from '@angular/common';
import {ButtonModule} from 'primeng/button';

@Component({
  selector: 'app-user-details-dialog',
  imports: [
    DialogModule,
    NgIf,
    ButtonModule
  ],
  templateUrl: './user-details-dialog.component.html',
  styleUrl: './user-details-dialog.component.css',
  standalone: true
})
export class UserDetailsDialogComponent {
  @Input() open = false;

  @Input() userMetrics!: UserMetrics;

  @Input() username!: string;

  @Output() closed = new EventEmitter<void>();
}
