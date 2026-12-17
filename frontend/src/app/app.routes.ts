import { Routes } from '@angular/router';

import { authGuard, guestGuard } from './core/guards/auth.guard';
import { LoginComponent } from './features/auth/login/login.component';
import { RegisterComponent } from './features/auth/register/register.component';
import { ModelsPlaceholderComponent } from './features/models/models-placeholder.component';
import { StudioPlaceholderComponent } from './features/studio/studio-placeholder.component';

export const routes: Routes = [
  {
    path: 'login',
    component: LoginComponent,
    canActivate: [guestGuard],
  },
  {
    path: 'register',
    component: RegisterComponent,
    canActivate: [guestGuard],
  },
  {
    path: 'studio',
    component: StudioPlaceholderComponent,
    canActivate: [authGuard],
  },
  {
    path: 'models',
    component: ModelsPlaceholderComponent,
    canActivate: [authGuard],
  },
  {
    path: '',
    redirectTo: 'studio',
    pathMatch: 'full',
  },
  {
    path: '**',
    redirectTo: 'studio',
  },
];
