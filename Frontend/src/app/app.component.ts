import {Component, OnInit} from '@angular/core';
import { RouterOutlet} from '@angular/router';
import {Title} from '@angular/platform-browser';
import {ToastModule} from 'primeng/toast';
import {LoadingService} from './service/loading.service';
import { CommonModule } from '@angular/common';
import {NgxLoadingModule} from 'ngx-loading';
import {toSignal} from '@angular/core/rxjs-interop';

@Component({
  selector: 'app-root',
  imports: [
    RouterOutlet,
    ToastModule,
    CommonModule,
    NgxLoadingModule
  ],
  templateUrl: './app.component.html',
  styleUrl: './app.component.css',
  standalone: true
})
export class AppComponent implements OnInit {

  private title: string = 'Tvitter';
  isLoading!: any;

  loaderConfig = {
    fullScreenBackdrop: true,
    backdropBorderRadius: '0px'
  };

  constructor(private titleService: Title,
              private loadingService: LoadingService) {
    this.isLoading = toSignal(this.loadingService.loading$, { initialValue: false });
  }

  ngOnInit(): void {
    this.titleService.setTitle(this.title);
  }
}
