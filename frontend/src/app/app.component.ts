
import { Component, OnInit, signal } from '@angular/core';
import {
  Router,
  RouterLink,
  RouterLinkActive,
  RouterOutlet,
} from '@angular/router';

type ThemeMode = 'light' | 'dark' | 'system';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  templateUrl: './app.component.html',
  styleUrl: './app.component.scss',
})
export class AppComponent implements OnInit {
  theme = signal<ThemeMode>('dark');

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

  constructor(private router: Router) {}

  get activePage(): string {
    return this.navigation.find(
      item => item.path === this.router.url
    )?.name ?? 'Overview';
  }

  ngOnInit(): void {
    const saved = localStorage.getItem('luffy-box-theme') as ThemeMode | null;
    this.setTheme(saved || 'dark');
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
