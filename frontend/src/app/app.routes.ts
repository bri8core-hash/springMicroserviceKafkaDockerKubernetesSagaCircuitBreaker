import { Routes } from '@angular/router';

import { authGuard } from './core/auth.guard';

export const routes: Routes = [
  {
    path: 'login',
    title: 'Sign in · Meridian Front Office',
    loadComponent: () => import('./pages/login.component').then((m) => m.LoginComponent)
  },
  {
    path: '',
    canActivate: [authGuard],
    loadComponent: () => import('./pages/shell.component').then((m) => m.ShellComponent),
    children: [
      { path: '', pathMatch: 'full', redirectTo: 'dashboard' },
      {
        path: 'dashboard',
        title: 'Dashboard · Meridian Front Office',
        loadComponent: () => import('./pages/dashboard.component').then((m) => m.DashboardComponent)
      },
      {
        path: 'customers',
        title: 'Customers · Meridian Front Office',
        loadComponent: () => import('./pages/customers.component').then((m) => m.CustomersComponent)
      },
      {
        path: 'accounts',
        title: 'Accounts · Meridian Front Office',
        loadComponent: () => import('./pages/accounts.component').then((m) => m.AccountsComponent)
      },
      {
        path: 'transfers',
        title: 'Transfers · Meridian Front Office',
        loadComponent: () => import('./pages/transfers.component').then((m) => m.TransfersComponent)
      },
      {
        path: 'payments',
        title: 'Payments · Meridian Front Office',
        loadComponent: () => import('./pages/payments.component').then((m) => m.PaymentsComponent)
      }
    ]
  },
  { path: '**', redirectTo: 'dashboard' }
];
