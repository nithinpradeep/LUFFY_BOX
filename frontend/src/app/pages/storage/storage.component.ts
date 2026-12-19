import {
  Component,
  OnInit,
  OnDestroy,
  inject,
  ChangeDetectorRef,
} from '@angular/core';

import { CommonModule } from '@angular/common';
import { interval, Subscription } from 'rxjs';

import {
  StorageService,
  StorageDisk,
  StoragePartition,
  SmartReport,
  FilesystemUsage,
} from '../../services/storage.service';

@Component({
  selector: 'app-storage',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './storage.component.html',
  styleUrl: './storage.component.scss',
})
export class StorageComponent implements OnInit, OnDestroy {
  private readonly storageService = inject(StorageService);
  private readonly cdr = inject(ChangeDetectorRef);
  private pollingSubscriptions = new Subscription();

  lastUpdated: Date | null = null;
  filesystemRefreshing = false;

  disks: StorageDisk[] = [];

  smartReports: Record<string, SmartReport | null> = {};
  smartLoading: Record<string, boolean> = {};
  smartErrors: Record<string, string | null> = {};
  filesystemUsage: FilesystemUsage | null = null;

  loading = true;
  error: string | null = null;

  ngOnInit(): void {
    this.loadDisks();
    this.startAutomaticMonitoring();
  }

  get totalCapacityGb(): number {
    return this.disks.reduce(
      (total, disk) => total + disk.capacity_gb,
      0
    );
  }

  get totalPartitions(): number {
    return this.disks.reduce(
      (total, disk) => total + disk.partitions.length,
      0
    );
  }

  get allPartitions(): (StoragePartition & { diskName: string })[] {
    return this.disks.flatMap(disk =>
      disk.partitions.map(partition => ({
        ...partition,
        diskName: disk.name,
      }))
    );
  }

  get mountedPartitions(): number {
    return this.allPartitions.filter(
      partition => !!partition.mount_point
    ).length;
  }

  formatCapacity(sizeGb: number): string {
    return sizeGb >= 1024
      ? `${(sizeGb / 1024).toFixed(2)} TiB`
      : `${sizeGb.toFixed(2)} GiB`;
  }

  loadDisks(): void {
    this.loading = true;
    this.error = null;

    this.storageService.getDisks().subscribe({
      next: response => {
        this.disks = response.disks;
        this.filesystemUsage = response.filesystem_usage;
        this.lastUpdated = new Date();
        this.loading = false;


        // Remove old SMART results for disks no longer detected.
        const detectedNames = new Set(
          this.disks.map(disk => disk.name)
        );

        for (const name of Object.keys(this.smartReports)) {
          if (!detectedNames.has(name)) {
            delete this.smartReports[name];
            delete this.smartLoading[name];
            delete this.smartErrors[name];
          }
        }

        this.disks.forEach(disk => {
          this.loadSmartReport(disk.name);
        });

        this.cdr.detectChanges();
      },

      error: err => {
        console.error('Storage API error:', err);

        this.error = 'Unable to load storage devices.';
        this.filesystemUsage = null;
        this.loading = false;

        this.cdr.detectChanges();
      },
    });
  }

  loadSmartReport(diskName: string): void {
    this.smartLoading[diskName] = true;
    this.smartErrors[diskName] = null;

    this.storageService.getSmartReport(diskName).subscribe({
      next: report => {
        this.smartReports[diskName] = report;
        this.smartLoading[diskName] = false;

        this.cdr.detectChanges();
      },

      error: err => {
        console.error(
          `SMART report error for ${diskName}:`,
          err
        );

        this.smartReports[diskName] = null;
        this.smartLoading[diskName] = false;
        this.smartErrors[diskName] =
          err?.error?.detail || 'Unable to retrieve SMART information.';

        this.cdr.detectChanges();
      },
    });
  }

  refreshSmart(diskName: string): void {
    this.loadSmartReport(diskName);
  }

  refreshDisks(): void {
    this.loadDisks();
  }

  getSmartHealthClass(status: string | undefined): string {
    switch ((status || '').toUpperCase()) {
      case 'PASSED':
        return 'smart-good';

      case 'FAILED':
        return 'smart-danger';

      default:
        return 'smart-unknown';
    }
  }

  formatTemperature(temperature: number | null | undefined): string {
    return temperature == null
      ? '—'
      : `${temperature} °C`;
  }

  formatHours(hours: number | null | undefined): string {
    if (hours == null) {
      return '—';
    }

    const days = Math.floor(hours / 24);
    const remainingHours = hours % 24;

    return days > 0
      ? `${days} days ${remainingHours} hours`
      : `${hours} hours`;
  }

  formatFilesystemCapacity(value: number | null | undefined): string {
    if (value == null) {
      return '—';
    }

    return this.formatCapacity(value);
  }

  get filesystemUsagePercent(): number {
    const percent = this.filesystemUsage?.usage_percent;
    return percent == null ? 0 : Math.min(100, Math.max(0, percent));
  }

  get filesystemUsageLabel(): string {
    return this.filesystemUsage?.usage_percent == null
      ? 'Unavailable'
      : `${this.filesystemUsagePercent.toFixed(2)}% used`;
  }

  private startAutomaticMonitoring(): void {

  // Refresh disk and filesystem information every 30 seconds.
    this.pollingSubscriptions.add(
      interval(30_000).subscribe(() => {
        this.refreshFilesystem();
      })
    );

    // Refresh SMART information every 60 seconds.
    this.pollingSubscriptions.add(
      interval(60_000).subscribe(() => {
        this.disks.forEach(disk => {
          this.loadSmartReport(disk.name);
        });
      })
    );
  }

  private refreshFilesystem(): void {

    if (this.filesystemRefreshing || this.loading) {
      return;
    }

    this.filesystemRefreshing = true;

    this.storageService.getDisks().subscribe({
      next: response => {
        this.disks = response.disks;
        this.filesystemUsage = response.filesystem_usage;
        this.lastUpdated = new Date();
        this.filesystemRefreshing = false;

        this.cdr.detectChanges();
      },

      error: err => {
        console.error('Automatic storage refresh failed:', err);

        // Keep the last successful readings visible.
        this.filesystemRefreshing = false;

        this.cdr.detectChanges();
      },
    });
  }

  ngOnDestroy(): void {
    this.pollingSubscriptions.unsubscribe();
  }

}
