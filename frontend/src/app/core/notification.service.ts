import { Injectable, signal } from '@angular/core';

export interface Toast {
  id: number;
  tone: 'ok' | 'bad' | 'info';
  text: string;
}

@Injectable({ providedIn: 'root' })
export class NotificationService {
  private sequence = 0;
  private readonly items = signal<Toast[]>([]);

  readonly toasts = this.items.asReadonly();

  push(text: string, tone: Toast['tone'] = 'info'): void {
    const id = ++this.sequence;
    this.items.update((list) => [...list, { id, tone, text }]);
    setTimeout(() => this.dismiss(id), 5500);
  }

  ok(text: string): void {
    this.push(text, 'ok');
  }

  error(text: string): void {
    this.push(text, 'bad');
  }

  dismiss(id: number): void {
    this.items.update((list) => list.filter((toast) => toast.id !== id));
  }
}
