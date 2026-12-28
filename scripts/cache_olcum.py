"""Çalışan sitede bir kısa linkin yanıt süresini ölçer.

Kullanım: python scripts/cache_olcum.py http://localhost:8000/KOD
Bir kez CACHE_ENABLED=true, bir kez false ile çalıştırıp sonuçları karşılaştırın.
"""

import http.client
import statistics
import sys
import time
from urllib.parse import urlsplit

COUNT = 1000

url = urlsplit(sys.argv[1])
connection = http.client.HTTPConnection(url.hostname, url.port or 80)
times = []
for _ in range(COUNT + 50):
    start = time.perf_counter()
    connection.request("GET", url.path)
    response = connection.getresponse()
    response.read()
    times.append((time.perf_counter() - start) * 1000)
    if response.status != 307:
        sys.exit(f"Beklenmeyen yanıt: {response.status}")
times = sorted(times[50:])  # ilk istekler ısınma sayılır
print(f"Son yanıt X-Cache: {response.headers['X-Cache']}")
print(f"{COUNT} istek | ortanca {statistics.median(times):.2f} ms | p95 {times[int(COUNT * 0.95)]:.2f} ms")
