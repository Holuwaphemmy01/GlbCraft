import { Routes } from '@angular/router';

import { authGuard, guestGuard } from './core/guards/auth.guard';
import { LoginPlaceholderComponent } from './features/auth/login-placeholder.component';
import { RegisterPlaceholderComponent } from './features/auth/register-placeholder.component';
import { ModelsPlaceholderComponent } from './features/models/models-placeholder.component';
import { StudioPlaceholderComponent } from './features/studio/studio-placeholder.component';

export const routes: Routes = [
  {
    path: 'login',
    component: LoginPlaceholderComponent,
    canActivate: [guestGuard],
  },
  {
    path: 'register',
    component: RegisterPlaceholderComponent,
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
