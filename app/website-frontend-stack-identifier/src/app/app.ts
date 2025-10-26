import { HttpClient } from '@angular/common/http';
import { Component, signal } from '@angular/core';

@Component({
  selector: 'app-root',
  standalone: true,
  templateUrl: './app.html',
  styleUrls: ['./app.scss']
})
export class App {
  title = 'StackDetector';
  apiStatus = signal<string | null>(null);

  constructor(private http: HttpClient) {}

  ping() {
    this.http.get<{ status: string }>('http://localhost:8000/api/v1/healthz')
      .subscribe({
        next: (res) => this.apiStatus.set(res.status),
        error: () => this.apiStatus.set('error')
      });
  }
}