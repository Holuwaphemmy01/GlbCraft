import { Routes } from '@angular/router';

import { authGuard, guestGuard } from './core/guards/auth.guard';
import { LoginComponent } from './features/auth/login/login.component';
import { RegisterComponent } from './features/auth/register/register.component';
import { ModelsPlaceholderComponent } from './features/models/models-placeholder.component';
import { StudioPlaceholderComponent } from './features/studio/studio-placeholder.component';
import { StudioLayoutComponent } from './shared/layouts/studio-layout/studio-layout.component';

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
    path: '',
    component: StudioLayoutComponent,
    canActivate: [authGuard],
    children: [
      {
        path: 'studio',
        component: StudioPlaceholderComponent,
      },
      {
        path: 'models',
        component: ModelsPlaceholderComponent,
      },
      {
        path: '',
        redirectTo: 'studio',
        pathMatch: 'full',
      },
    ],
  },
  {
    path: '**',
    redirectTo: 'studio',
  },
];
