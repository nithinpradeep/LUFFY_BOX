
import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';

export type AlertStatus = 'active' | 'acknowledged' | 'resolved';
export type AlertSeverity = 'info' | 'warning' | 'critical';

export interface SystemAlert {
  _id: string;
  alert_id: string;
  category: string;
  severity: AlertSeverity;
  title: string;
  message: string;
  source: string;
  status: AlertStatus;
  created_at: string;
  updated_at: string;
  acknowledged_at: string | null;
  resolved_at: string | null;
}

export interface AlertListResponse {
  count: number;
  alerts: SystemAlert[];
}

export interface SystemEvent {
  _id: string;
  event_id: string;
  category: string;
  event_type: string;
  title: string;
  message: string;
  source: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface EventListResponse {
  count: number;
  events: SystemEvent[];
}

@Injectable({
  providedIn: 'root',
})
export class AlertsService {
  private readonly http = inject(HttpClient);

  private readonly apiUrl = 'http://127.0.0.1:8000/api/v1';

  getAlerts(
    status?: string,
    limit = 100
  ): Observable<AlertListResponse> {
    let params = new HttpParams().set('limit', limit);

    if (status && status !== 'all') {
      params = params.set('status', status);
    }

    return this.http.get<AlertListResponse>(
      `${this.apiUrl}/alerts`,
      { params }
    );
  }

  getEvents(
    category?: string,
    limit = 100
  ): Observable<EventListResponse> {
    let params = new HttpParams().set('limit', limit);

    if (category && category !== 'all') {
      params = params.set('category', category);
    }

    return this.http.get<EventListResponse>(
      `${this.apiUrl}/events`,
      { params }
    );
  }

  acknowledgeAlert(alertId: string): Observable<SystemAlert> {
    return this.http.patch<SystemAlert>(
      `${this.apiUrl}/alerts/${encodeURIComponent(alertId)}/acknowledge`,
      {}
    );
  }

  resolveAlert(alertId: string): Observable<SystemAlert> {
    return this.http.post<SystemAlert>(
      `${this.apiUrl}/alerts/${encodeURIComponent(alertId)}/resolve`,
      {}
    );
  }
}
