"""Bounded-cardinality per-process HTTP metrics. No request content stored."""
import threading
from collections import defaultdict

class Metrics:
    def __init__(self):
        self.lock=threading.Lock();self.counts=defaultdict(int);self.seconds=defaultdict(float)
    def observe(self,route,status,seconds):
        key=(route,status)
        with self.lock:
            self.counts[key]+=1;self.seconds[route]+=seconds
    def render(self):
        with self.lock:
            lines=['# TYPE arag_http_requests_total counter']
            for (route,status),count in sorted(self.counts.items()):
                lines.append(f'arag_http_requests_total{{route="{route}",status="{status}"}} {count}')
            lines.append('# TYPE arag_http_duration_seconds_sum counter')
            for route,total in sorted(self.seconds.items()):
                lines.append(f'arag_http_duration_seconds_sum{{route="{route}"}} {total:.6f}')
            return '\n'.join(lines)+'\n'
