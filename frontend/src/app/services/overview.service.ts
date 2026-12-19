
import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

export interface OverviewDisk {
  id: string;
  name: string;
  model: string | null;
  serial: string | null;
  capacity_gb: number;
  interface: string;
  temperature: number | null;
  health: string;
  smart_available: boolean;
  data_source: string;
}

export interface OverviewResponse {
  application: string;
  data_mode: string;

  system: {
    cpu_usage: number;
    memory: {
      total_gb: number;
      used_gb: number;
      usage_percent: number;
    };
  };

  storage: {
    total_gb: number;
    used_gb: number | null;
    free_gb: number | null;
    usage_percent: number | null;
    data_source: string;
  };

  raid: {
    status: string;
    level: string | null;
  };

  disk_health: {
    detected: number;
    healthy: number;
    status: string;
    smart_available: boolean;
  };

  disks: OverviewDisk[];
  smart_error: string | null;
}

export interface AlertListResponse {
  count: number;
  alerts: Array<{
    alert_id: string;
    status: string;
    severity: string;
    title: string;
  }>;
}

@Injectable({
  providedIn: 'root',
})
export class OverviewService {
  private readonly http = inject(HttpClient);

  private readonly apiUrl = 'http://127.0.0.1:8000/api/v1';

  getOverview(): Observable<OverviewResponse> {
    return this.http.get<OverviewResponse>(
      `${this.apiUrl}/overview`
    );
  }

  getAlerts(): Observable<AlertListResponse> {
    return this.http.get<AlertListResponse>(
        `${this.apiUrl}/alerts`
    );
    }
}
