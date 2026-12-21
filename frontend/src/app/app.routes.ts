
import { Routes } from '@angular/router';

export const routes: Routes = [
  {
    path: '',
    redirectTo: 'overview',
    pathMatch: 'full',
  },
  {
    path: 'overview',
    loadComponent: () =>
      import('./pages/overview/overview.component')
        .then(m => m.OverviewComponent),
  },
  {
    path: 'storage',
    loadComponent: () =>
      import('./pages/storage/storage.component')
        .then(m => m.StorageComponent),
  },
  {
    path: 'logs',
    loadComponent: () =>
      import('./pages/alerts/alerts.component')
        .then(m => m.AlertsComponent),
  },
  {
    path: '**',
    redirectTo: 'overview',
  },
];
