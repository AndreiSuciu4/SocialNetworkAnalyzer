import {Component, OnInit} from '@angular/core';
import {FormBuilder, FormGroup, ReactiveFormsModule, Validators} from '@angular/forms';
import {Router} from '@angular/router';
import {CardModule} from 'primeng/card';
import {InputTextModule} from 'primeng/inputtext';
import {ButtonModule} from 'primeng/button';
import {NgIf} from '@angular/common';
import {UserService} from '../../service/user.service';
import {LoadingService} from '../../service/loading.service';

@Component({
  selector: 'app-login-page',
  imports: [
    CardModule,
    ReactiveFormsModule,
    InputTextModule,
    ButtonModule,
    NgIf
  ],
  templateUrl: './login-page.component.html',
  styleUrl: './login-page.component.css',
  standalone: true,
})
export class LoginPageComponent implements OnInit{
  loginForm!: FormGroup;
  error: boolean = false;

  constructor(private formBuilder: FormBuilder,
              private userService: UserService,
              private loading: LoadingService,
              private router: Router) { }

  ngOnInit() {
    this.loginForm = this.formBuilder.group({
      username: ['', [Validators.required]],
      password: ['', Validators.required]
    });
  }

  onLogin() {
    if (this.loginForm.valid) {
      this.loading.show();
      this.userService.authenticate(this.loginForm.value).subscribe({
        next: (response) => {
          if (response) {
            let token = response.body.token;
            sessionStorage.setItem("token", token);
            this.loading.hide();
            this.error = false;
            this.router.navigate(['home-page']).then();
          }
        },
        error: (_: any) => {
          this.error = true;
          this.loading.hide();
        }
      });
    }
  }

  onRegister() {
    this.router.navigate(["register"]);
  }
}
