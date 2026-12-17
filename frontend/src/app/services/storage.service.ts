
import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

export interface StoragePartition {
  name: string;
  device: string;
  size_bytes: number;
  size_gb: number;
  filesystem: string | null;
  mount_point: string | null;
}

export interface StorageDisk {
  name: string;
  device: string;
  model: string | null;
  serial: string | null;
  capacity_bytes: number;
  capacity_gb: number;
  interface: string;
  partitions: StoragePartition[];
  partition_count: number;
}

export interface StorageResponse {
  data_source: string;
  disk_count: number;
  disks: StorageDisk[];
}

@Injectable({
  providedIn: 'root',
})
export class StorageService {
  private readonly http = inject(HttpClient);

  private readonly apiUrl = 'http://127.0.0.1:8000/api/v1';

  getDisks(): Observable<StorageResponse> {
    return this.http.get<StorageResponse>(
      `${this.apiUrl}/storage/disks`
    );
  }
}
