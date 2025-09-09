import {Component, OnInit} from '@angular/core';
import {CardModule} from 'primeng/card';
import {FormBuilder, FormGroup, ReactiveFormsModule, Validators} from '@angular/forms';
import {InputTextModule} from 'primeng/inputtext';
import {NgIf} from '@angular/common';
import {ButtonModule} from 'primeng/button';
import {Router} from '@angular/router';
import {UserService} from '../../service/user.service';
import {LoadingService} from '../../service/loading.service';

@Component({
  selector: 'app-register-page',
  imports: [
    CardModule,
    ReactiveFormsModule,
    InputTextModule,
    NgIf,
    ButtonModule
  ],
  templateUrl: './register-page.component.html',
  styleUrl: './register-page.component.css',
  standalone: true
})
export class RegisterPageComponent implements OnInit{
  registerForm!: FormGroup;
  error: boolean = false;

  constructor(private formBuilder: FormBuilder,
              private userService: UserService,
              private loading: LoadingService,
              private router: Router) { }

  ngOnInit() {
    this.registerForm = this.formBuilder.group({
      'fullname': ['', Validators.required],
      'username': ['', [Validators.required]],
      'password': ['', [Validators.required, Validators.minLength(3)]]
    });
  }

  onRegister() {
    if (this.registerForm.valid) {
      this.loading.show();
      this.userService.register(this.registerForm.value).subscribe({
        next: (response) => {
          if (response) {
            let token = response.body.token;
            sessionStorage.setItem("token", token);
            this.loading.hide();
            this.error = false;
            this.router.navigate(["home-page"]).then();
          }
        },
        error: (_: any) => {
          this.error = true;
          this.loading.hide();
        }
      });
    }
  }
}
