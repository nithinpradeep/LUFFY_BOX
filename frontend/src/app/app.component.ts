
import { Component, OnInit, OnDestroy, signal } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import {
  Router,
  RouterLink,
  RouterLinkActive,
  RouterOutlet,
} from '@angular/router';
import { interval, Subscription } from 'rxjs';

import { OverviewService } from './services/overview.service';

type ThemeMode = 'light' | 'dark' | 'system';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet, RouterLink, RouterLinkActive, DecimalPipe],
  templateUrl: './app.component.html',
  styleUrl: './app.component.scss',
})
export class AppComponent implements OnInit, OnDestroy {
  theme = signal<ThemeMode>('dark');

  storageUsage: number | null = null;
  activeAlertCount: number | null = null;

  private pollingSubscription?: Subscription;
  private overviewRequest?: Subscription;
  private alertsRequest?: Subscription;

  navigation = [
    { name: 'Overview', icon: '▦', path: '/overview', section: 'MAIN' },
    { name: 'Storage & Disks', icon: '▤', path: '/storage', section: 'MAIN' },
    { name: 'RAID Manager', icon: '▥', path: '/raid', section: 'MAIN' },
    { name: 'File Manager', icon: '▣', path: '/files', section: 'MAIN' },
    { name: 'Network', icon: '⌁', path: '/network', section: 'SYSTEM' },
    { name: 'System Monitor', icon: '◷', path: '/monitor', section: 'SYSTEM' },
    { name: 'Alerts & Logs', icon: '♧', path: '/logs', section: 'SYSTEM' },
    { name: 'Settings', icon: '⚙', path: '/settings', section: 'SYSTEM' },
  ];

  constructor(
    private router: Router,
    private overviewService: OverviewService,
  ) {}

  get activePage(): string {
    return this.navigation.find(
      item => item.path === this.router.url
    )?.name ?? 'Overview';
  }

  ngOnInit(): void {
    const saved = localStorage.getItem('luffy-box-theme') as ThemeMode | null;
    this.setTheme(saved || 'dark');

    this.refreshSidebarData();

    this.pollingSubscription = interval(30000).subscribe(() => {
      this.refreshSidebarData();
    });
  }

  ngOnDestroy(): void {
    this.pollingSubscription?.unsubscribe();
    this.overviewRequest?.unsubscribe();
    this.alertsRequest?.unsubscribe();
  }

  refreshSidebarData(): void {
    this.overviewRequest?.unsubscribe();

    this.overviewRequest = this.overviewService.getOverview().subscribe({
      next: response => {

        this.storageUsage = response.storage.usage_percent;
      },
      error: error => {
        console.error('Sidebar storage update failed:', error);
      },
    });

    this.alertsRequest?.unsubscribe();

    this.alertsRequest = this.overviewService.getAlerts().subscribe({
      next: response => {
        this.activeAlertCount = response.alerts.filter(
          alert =>
            alert.status === 'active' ||
            alert.status === 'acknowledged'
        ).length;
      },
      error: error => {
        console.error('Sidebar alerts update failed:', error);
      },
    });
  }

  setTheme(mode: ThemeMode): void {
    this.theme.set(mode);
    localStorage.setItem('luffy-box-theme', mode);

    const resolved = mode === 'system'
      ? (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light')
      : mode;

    document.documentElement.setAttribute('data-theme', resolved);
  }
}
