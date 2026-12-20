import { Routes } from '@angular/router';
import { authGuard } from './core/auth.guard';

export const routes: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'buildings' },
  {
    path: 'login',
    data: { mode: 'login' },
    title: 'Sign in · Wildfire Damage',
    loadComponent: () => import('./pages/auth/auth-page').then((m) => m.AuthPage),
  },
  {
    path: 'register',
    data: { mode: 'register' },
    title: 'Register · Wildfire Damage',
    loadComponent: () => import('./pages/auth/auth-page').then((m) => m.AuthPage),
  },
  {
    path: 'buildings',
    canActivate: [authGuard],
    title: 'Catalog · Wildfire Damage',
    loadComponent: () => import('./pages/buildings/buildings-page').then((m) => m.BuildingsPage),
  },
  {
    path: 'buildings/:id',
    canActivate: [authGuard],
    title: 'Building · Wildfire Damage',
    loadComponent: () => import('./pages/building-detail/building-detail-page').then((m) => m.BuildingDetailPage),
  },
  {
    path: 'predict',
    canActivate: [authGuard],
    title: 'Manual prediction · Wildfire Damage',
    loadComponent: () => import('./pages/predict/predict-page').then((m) => m.PredictPage),
  },
  {
    path: 'predictions/:id',
    canActivate: [authGuard],
    title: 'Prediction · Wildfire Damage',
    loadComponent: () => import('./pages/prediction-detail/prediction-detail-page').then((m) => m.PredictionDetailPage),
  },
  {
    path: 'history',
    canActivate: [authGuard],
    title: 'History · Wildfire Damage',
    loadComponent: () => import('./pages/history/history-page').then((m) => m.HistoryPage),
  },
  {
    path: 'stats',
    canActivate: [authGuard],
    title: 'Statistics · Wildfire Damage',
    loadComponent: () => import('./pages/stats/stats-page').then((m) => m.StatsPage),
  },
  { path: '**', redirectTo: 'buildings' },
];
