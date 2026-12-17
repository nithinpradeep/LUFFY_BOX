
import {
  Component,
  OnInit,
  inject,
  ChangeDetectorRef,
} from '@angular/core';

import { CommonModule } from '@angular/common';

import {
  StorageService,
  StorageDisk,
  StoragePartition,
} from '../../services/storage.service';

@Component({
  selector: 'app-storage',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './storage.component.html',
  styleUrl: './storage.component.scss',
})
export class StorageComponent implements OnInit {
  private readonly storageService = inject(StorageService);
  private readonly cdr = inject(ChangeDetectorRef);

  disks: StorageDisk[] = [];
  loading = true;
  error: string | null = null;
  

  ngOnInit(): void {
    this.loadDisks();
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
        this.loading = false;

        this.cdr.detectChanges();
      },
      error: err => {
        console.error('Storage API error:', err);

        this.error = 'Unable to load storage devices.';
        this.loading = false;

        this.cdr.detectChanges();
      },
    });
  }


  refreshDisks(): void {
    this.loadDisks();
  }
}
