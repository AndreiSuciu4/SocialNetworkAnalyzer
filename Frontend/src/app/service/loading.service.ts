import { Injectable } from '@angular/core';
import { BehaviorSubject } from 'rxjs';

@Injectable({ providedIn: 'root' })
export class LoadingService {
  private _loading = new BehaviorSubject<boolean>(false);
  loading$ = this._loading.asObservable();
  private count: number = 0;

  show() {
    this.count++;
    this._loading.next(true);
  }

  hide() {
    this.count--;

    if (this.count == 0) {
      this._loading.next(false);
    }
  }
}
