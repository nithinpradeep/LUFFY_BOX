
import {
  Component,
  OnInit,
  OnDestroy,
  inject,
  ChangeDetectorRef,
} from '@angular/core';

import { CommonModule } from '@angular/common';
import { forkJoin, interval, Subscription } from 'rxjs';

import {
  AlertsService,
  SystemAlert,
  SystemEvent,
} from '../../services/alerts.service';

type AlertFilter = 'all' | 'active' | 'acknowledged' | 'resolved';
type EventCategory = 'all' | 'storage' | 'disk_health' | 'temperature' | 'system';
type ActiveTab = 'alerts' | 'events';

@Component({
  selector: 'app-alerts',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './alerts.component.html',
  styleUrl: './alerts.component.scss',
})
export class AlertsComponent implements OnInit, OnDestroy {
  private readonly alertsService = inject(AlertsService);
  private readonly cdr = inject(ChangeDetectorRef);

  private pollingSubscription?: Subscription;
  private refreshRequest?: Subscription;
  private eventRequest?: Subscription;
  private actionRequest?: Subscription;

  activeTab: ActiveTab = 'alerts';
  alertFilter: AlertFilter = 'all';
  eventCategory: EventCategory = 'all';

  alerts: SystemAlert[] = [];
  events: SystemEvent[] = [];

  loadingAlerts = true;
  loadingEvents = false;
  refreshing = false;

  error: string | null = null;
  successMessage: string | null = null;
  lastUpdated: Date | null = null;

  actionLoadingId: string | null = null;

  expandedAlertIds = new Set<string>();
  expandedEventIds = new Set<string>();

  ngOnInit(): void {
    this.refreshData();

    this.pollingSubscription = interval(30_000).subscribe(() => {
      if (!this.refreshing && !this.actionLoadingId) {
        this.refreshData();
      }
    });
  }

  get activeCount(): number {
    return this.alerts.filter(a => a.status === 'active').length;
  }

  get acknowledgedCount(): number {
    return this.alerts.filter(a => a.status === 'acknowledged').length;
  }

  get resolvedCount(): number {
    return this.alerts.filter(a => a.status === 'resolved').length;
  }

  get filteredAlerts(): SystemAlert[] {
    if (this.alertFilter === 'all') {
      return this.alerts;
    }

    return this.alerts.filter(
      alert => alert.status === this.alertFilter
    );
  }

  refreshData(): void {
    if (this.refreshing) return;

    this.refreshing = true;
    this.error = null;

    const category = this.eventCategory === 'all'
      ? undefined
      : this.eventCategory;

    this.refreshRequest?.unsubscribe();

    this.refreshRequest = forkJoin({
      alerts: this.alertsService.getAlerts(),
      events: this.alertsService.getEvents(category),
    }).subscribe({
      next: response => {
        this.alerts = response.alerts.alerts;
        this.events = response.events.events;

        this.lastUpdated = new Date();
        this.loadingAlerts = false;
        this.loadingEvents = false;
        this.refreshing = false;

        this.cdr.detectChanges();
      },

      error: err => {
        console.error('Alerts and events refresh failed:', err);

        this.error = 'Unable to refresh system information.';
        this.loadingAlerts = false;
        this.loadingEvents = false;
        this.refreshing = false;

        this.cdr.detectChanges();
      },
    });
  }

  setTab(tab: ActiveTab): void {
    this.activeTab = tab;
  }

  setAlertFilter(filter: AlertFilter): void {
    this.alertFilter = filter;
  }

  setEventCategory(category: EventCategory): void {
    if (this.eventCategory === category) return;

    this.eventCategory = category;
    this.loadingEvents = true;
    this.eventRequest?.unsubscribe();

    this.eventRequest = this.alertsService.getEvents(
      category === 'all' ? undefined : category
    ).subscribe({
      next: response => {
        this.events = response.events;
        this.loadingEvents = false;
        this.cdr.detectChanges();
      },

      error: err => {
        console.error('Event filtering failed:', err);
        this.error = 'Unable to load filtered events.';
        this.loadingEvents = false;
        this.cdr.detectChanges();
      },
    });
  }

  acknowledgeAlert(alert: SystemAlert): void {
    if (alert.status !== 'active' || this.actionLoadingId) return;

    this.performAlertAction(
      alert,
      'acknowledged',
      () => this.alertsService.acknowledgeAlert(alert.alert_id),
      'Alert acknowledged successfully.'
    );
  }

  resolveAlert(alert: SystemAlert): void {
    if (alert.status === 'resolved' || this.actionLoadingId) return;

    this.performAlertAction(
      alert,
      'resolved',
      () => this.alertsService.resolveAlert(alert.alert_id),
      'Alert resolved successfully.'
    );
  }

  private performAlertAction(
    alert: SystemAlert,
    action: 'acknowledged' | 'resolved',
    request: () => ReturnType<AlertsService['acknowledgeAlert']>,
    message: string
  ): void {
    this.actionLoadingId = alert.alert_id;
    this.error = null;
    this.successMessage = null;

    this.actionRequest?.unsubscribe();

    this.actionRequest = request().subscribe({
      next: updatedAlert => {
        this.alerts = this.alerts.map(item =>
          item.alert_id === alert.alert_id
            ? updatedAlert
            : item
        );

        this.actionLoadingId = null;
        this.successMessage = message;
        this.lastUpdated = new Date();

        this.cdr.detectChanges();
      },

      error: err => {
        console.error(`Alert ${action} action failed:`, err);

        this.actionLoadingId = null;
        this.error = `Unable to ${action} this alert.`;

        this.cdr.detectChanges();
      },
    });
  }

  toggleAlertDetails(alertId: string): void {
    if (this.expandedAlertIds.has(alertId)) {
      this.expandedAlertIds.delete(alertId);
    } else {
      this.expandedAlertIds.add(alertId);
    }
  }

  toggleEventDetails(eventId: string): void {
    if (this.expandedEventIds.has(eventId)) {
      this.expandedEventIds.delete(eventId);
    } else {
      this.expandedEventIds.add(eventId);
    }
  }

  getSeverityClass(severity: string): string {
    return `severity-${severity.toLowerCase()}`;
  }

  getStatusClass(status: string): string {
    return `status-${status.toLowerCase()}`;
  }

  formatCategory(category: string): string {
    return category.replace(/_/g, ' ');
  }

  ngOnDestroy(): void {
    this.pollingSubscription?.unsubscribe();
    this.refreshRequest?.unsubscribe();
    this.eventRequest?.unsubscribe();
    this.actionRequest?.unsubscribe();
  }
}
