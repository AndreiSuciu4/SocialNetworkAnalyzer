import { Injectable } from '@angular/core';
import * as CryptoJS from 'crypto-js';

@Injectable({
  providedIn: 'root'
})
export class CryptoService {

  private secretKey = 'my-secret-key';

  encryptObject(obj: any): string {
    const jsonString = JSON.stringify(obj);
    return CryptoJS.AES.encrypt(jsonString, this.secretKey).toString();
  }

  decryptObject(cipher: string): any {
    const bytes = CryptoJS.AES.decrypt(cipher, this.secretKey);
    const jsonString = bytes.toString(CryptoJS.enc.Utf8);
    return JSON.parse(jsonString);
  }
}
