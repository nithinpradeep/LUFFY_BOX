
import {
  Component,
  OnInit,
  OnDestroy,
  inject,
  ChangeDetectorRef,
} from '@angular/core';

import { CommonModule } from '@angular/common';
import { RouterLink } from '@angular/router';
import { interval, Subscription } from 'rxjs';

import {
  OverviewService,
  OverviewResponse,
} from '../../services/overview.service';

@Component({
  selector: 'app-overview',
  standalone: true,
  imports: [CommonModule, RouterLink],
  templateUrl: './overview.component.html',
  styleUrl: './overview.component.scss',
})
export class OverviewComponent implements OnInit, OnDestroy {
  private readonly overviewService = inject(OverviewService);
  private readonly cdr = inject(ChangeDetectorRef);

  private refreshSubscription?: Subscription;
  private pollingSubscription?: Subscription;

  overview: OverviewResponse | null = null;

  loading = true;
  error: string | null = null;
  lastUpdated: Date | null = null;

  ngOnInit(): void {
    this.loadOverview();

    this.pollingSubscription = interval(30000).subscribe(() => {
      this.loadOverview();
    });
  }

  ngOnDestroy(): void {
    this.pollingSubscription?.unsubscribe();
    this.refreshSubscription?.unsubscribe();
  }

  loadOverview(): void {
    this.refreshSubscription?.unsubscribe();

    if (!this.overview) {
      this.loading = true;
    }

    this.refreshSubscription = this.overviewService
      .getOverview()
      .subscribe({
        next: response => {
          this.overview = response;
          this.error = null;
          this.loading = false;
          this.lastUpdated = new Date();

          this.cdr.detectChanges();
        },
        error: err => {
          console.error('Overview API error:', err);

          this.error = 'Unable to load live NAS information.';
          this.loading = false;

          this.cdr.detectChanges();
        },
      });
  }

  get storageUsage(): number {
    return this.overview?.storage.usage_percent ?? 0;
  }

  get memoryUsage(): number {
    return this.overview?.system.memory.usage_percent ?? 0;
  }

  get diskHealthLabel(): string {
    if (!this.overview?.disk_health.smart_available) {
      return 'Unavailable';
    }

    return this.overview.disk_health.status === 'PASSED'
      ? 'Healthy'
      : this.overview.disk_health.status;
  }

  formatCapacity(value: number | null | undefined): string {
    if (value == null) return '—';

    return value >= 1024
      ? `${(value / 1024).toFixed(2)} TiB`
      : `${value.toFixed(2)} GiB`;
  }
}
