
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

export interface FilesystemUsage {
  total_bytes: number;
  used_bytes: number;
  available_bytes: number;
  usage_percent: number | null;
  total_gb: number | null;
  used_gb: number | null;
  available_gb: number | null;
}

export interface StorageResponse {
  data_source: string;
  disk_count: number;
  disks: StorageDisk[];
  filesystem_usage: FilesystemUsage;
}

export interface SmartAttributes {
  reallocated_sectors: number | null;
  pending_sectors: number | null;
  offline_uncorrectable: number | null;
  udma_crc_errors: number | null;
  reported_uncorrectable: number | null;
  command_timeouts: number | null;
}

export interface SmartSelfTest {
  number: number;
  description: string;
  status: string;
  remaining_percent: number;
  lifetime_hours: number;
  first_error_lba: string;
}

export interface SmartReport {
  data_source: string;
  device: string;
  model: string | null;
  serial: string | null;
  firmware: string | null;
  capacity_bytes: number | null;
  smart_supported: boolean;
  smart_enabled: boolean;
  health_status: string;
  temperature_celsius: number | null;
  power_on_hours: number | null;
  power_cycle_count: number | null;
  attributes: SmartAttributes;
  error_log: string;
  self_tests: SmartSelfTest[];
  latest_self_test: SmartSelfTest | null;
  smartctl_exit_code: number;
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

  getSmartReport(diskName: string): Observable<SmartReport> {
    return this.http.get<SmartReport>(
      `${this.apiUrl}/storage/disks/${encodeURIComponent(diskName)}/smart`
    );
  }
}
