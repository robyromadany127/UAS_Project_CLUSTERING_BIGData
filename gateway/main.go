package main

import (
	"bufio"
	"bytes"
	"embed"
	"encoding/csv"
	"encoding/json"
	"fmt"
	"io"
	"io/fs"
	"log"
	"net"
	"net/http"
	"net/http/httputil"
	"net/url"
	"os"
	"runtime"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"time"
)

//go:embed web/*
var embeddedWeb embed.FS

type cacheEntry struct {
	statusCode  int
	contentType string
	body        []byte
	expiresAt   time.Time
}

type ttlCache struct {
	mu      sync.RWMutex
	ttl     time.Duration
	entries map[string]cacheEntry
	hits    atomic.Int64
	misses  atomic.Int64
}

func newTTLCache(ttl time.Duration) *ttlCache {
	return &ttlCache{
		ttl:     ttl,
		entries: make(map[string]cacheEntry),
	}
}

func (c *ttlCache) get(key string) (cacheEntry, bool) {
	c.mu.RLock()
	ent, ok := c.entries[key]
	c.mu.RUnlock()
	if !ok || time.Now().After(ent.expiresAt) {
		if ok {
			c.mu.Lock()
			delete(c.entries, key)
			c.mu.Unlock()
		}
		return cacheEntry{}, false
	}
	return ent, true
}

func (c *ttlCache) set(key string, ent cacheEntry) {
	ent.expiresAt = time.Now().Add(c.ttl)
	c.mu.Lock()
	c.entries[key] = ent
	c.mu.Unlock()
}

type tokenBucket struct {
	tokens     float64
	lastRefill time.Time
}

type rateLimiter struct {
	mu      sync.Mutex
	rps     float64
	burst   float64
	buckets map[string]*tokenBucket
}

func newRateLimiter(rps, burst float64) *rateLimiter {
	return &rateLimiter{
		rps:     rps,
		burst:   burst,
		buckets: make(map[string]*tokenBucket),
	}
}

func (rl *rateLimiter) allow(ip string) bool {
	rl.mu.Lock()
	defer rl.mu.Unlock()
	now := time.Now()
	b, ok := rl.buckets[ip]
	if !ok {
		rl.buckets[ip] = &tokenBucket{tokens: rl.burst - 1, lastRefill: now}
		return true
	}
	elapsed := now.Sub(b.lastRefill).Seconds()
	b.tokens += elapsed * rl.rps
	if b.tokens > rl.burst {
		b.tokens = rl.burst
	}
	b.lastRefill = now
	if b.tokens < 1.0 {
		return false
	}
	b.tokens -= 1.0
	return true
}

func envStr(key, def string) string {
	if v := strings.TrimSpace(os.Getenv(key)); v != "" {
		return v
	}
	return def
}

func envInt(key string, def int) int {
	if v := strings.TrimSpace(os.Getenv(key)); v != "" {
		if n, err := strconv.Atoi(v); err == nil {
			return n
		}
	}
	return def
}

type gatewayServer struct {
	engineURL string
	cache     *ttlCache
	limiter   *rateLimiter
	proxy     *httputil.ReverseProxy
	client    *http.Client
	startTime time.Time
}

func newGatewayServer(engineURL string, cacheTTL time.Duration, rps, burst float64) (*gatewayServer, error) {
	u, err := url.Parse(engineURL)
	if err != nil {
		return nil, err
	}
	proxy := httputil.NewSingleHostReverseProxy(u)
	proxy.FlushInterval = -1 // immediate SSE flush

	return &gatewayServer{
		engineURL: strings.TrimRight(engineURL, "/"),
		cache:     newTTLCache(cacheTTL),
		limiter:   newRateLimiter(rps, burst),
		proxy:     proxy,
		client:    &http.Client{Timeout: 30 * time.Second},
		startTime: time.Now(),
	}, nil
}

func clientIP(r *http.Request) string {
	if xff := r.Header.Get("X-Real-IP"); xff != "" {
		return xff
	}
	host, _, err := net.SplitHostPort(r.RemoteAddr)
	if err != nil {
		return r.RemoteAddr
	}
	return host
}

func isCacheableGet(path string) bool {
	return path == "/api/summary" || path == "/api/clusters" || strings.HasPrefix(path, "/api/figures/")
}

func (g *gatewayServer) handleHealth(w http.ResponseWriter, r *http.Request) {
	var mem runtime.MemStats
	runtime.ReadMemStats(&mem)

	upstream := map[string]any{"status": "unreachable"}
	resp, err := g.client.Get(g.engineURL + "/health")
	if err == nil {
		defer resp.Body.Close()
		var parsed map[string]any
		if decErr := json.NewDecoder(resp.Body).Decode(&parsed); decErr == nil {
			upstream = parsed
		}
	}

	hits := g.cache.hits.Load()
	misses := g.cache.misses.Load()
	total := hits + misses
	hitRate := 0.0
	if total > 0 {
		hitRate = float64(hits) / float64(total) * 100.0
	}

	payload := map[string]any{
		"status":           "ok",
		"service":          "go-api-gateway",
		"uptime_sec":       int(time.Since(g.startTime).Seconds()),
		"go_version":       runtime.Version(),
		"goroutines":       runtime.NumGoroutine(),
		"go_alloc_mib":     fmt.Sprintf("%.2f", float64(mem.Alloc)/(1024*1024)),
		"go_sys_mib":       fmt.Sprintf("%.2f", float64(mem.Sys)/(1024*1024)),
		"cache_hits":       hits,
		"cache_misses":     misses,
		"cache_hit_pct":    fmt.Sprintf("%.1f", hitRate),
		"analytics_engine": upstream,
	}
	w.Header().Set("Content-Type", "application/json")
	_ = json.NewEncoder(w).Encode(payload)
}

// handleValidateCSV validates uploaded CSV files with O(1) streaming memory.
func (g *gatewayServer) handleValidateCSV(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		http.Error(w, "method not allowed", http.StatusMethodNotAllowed)
		return
	}
	r.Body = http.MaxBytesReader(w, r.Body, 50<<20) // 50 MB cap for quick CSV checks
	reader := csv.NewReader(bufio.NewReader(r.Body))
	reader.ReuseRecord = true

	header, err := reader.Read()
	if err != nil {
		http.Error(w, "failed to read CSV header: "+err.Error(), http.StatusBadRequest)
		return
	}
	cols := make([]string, len(header))
	copy(cols, header)

	var rowCount int64
	var badRows int64
	for {
		rec, readErr := reader.Read()
		if readErr == io.EOF {
			break
		}
		if readErr != nil {
			badRows++
			continue
		}
		if len(rec) != len(cols) {
			badRows++
		}
		rowCount++
	}

	w.Header().Set("Content-Type", "application/json")
	_ = json.NewEncoder(w).Encode(map[string]any{
		"status":         "valid",
		"columns":        cols,
		"column_count":   len(cols),
		"rows_streamed":  rowCount,
		"malformed_rows": badRows,
		"memory_mode":    "O(1) streaming",
	})
}

func (g *gatewayServer) handleAPI(w http.ResponseWriter, r *http.Request) {
	if !g.limiter.allow(clientIP(r)) {
		http.Error(w, "rate limit exceeded", http.StatusTooManyRequests)
		return
	}

	if r.URL.Path == "/api/validate-csv" {
		g.handleValidateCSV(w, r)
		return
	}

	// Cacheable GET endpoints
	if r.Method == http.MethodGet && isCacheableGet(r.URL.Path) {
		t0 := time.Now()
		cacheKey := r.URL.RequestURI()
		if ent, ok := g.cache.get(cacheKey); ok {
			g.cache.hits.Add(1)
			latMs := float64(time.Since(t0).Microseconds()) / 1000.0
			w.Header().Set("Content-Type", ent.contentType)
			w.Header().Set("X-Cache", "HIT")
			w.Header().Set("X-Cache-Latency-Ms", fmt.Sprintf("%.3f", latMs))
			w.WriteHeader(ent.statusCode)
			_, _ = w.Write(ent.body)
			return
		}

		// Fetch from upstream and populate cache on 200 OK
		resp, err := g.client.Get(g.engineURL + cacheKey)
		if err != nil {
			http.Error(w, "analytics engine unavailable: "+err.Error(), http.StatusBadGateway)
			return
		}
		defer resp.Body.Close()
		body, readErr := io.ReadAll(resp.Body)
		if readErr != nil {
			http.Error(w, "failed reading upstream response", http.StatusBadGateway)
			return
		}
		ct := resp.Header.Get("Content-Type")
		if ct == "" {
			ct = "application/octet-stream"
		}
		g.cache.misses.Add(1)
		if resp.StatusCode == http.StatusOK {
			g.cache.set(cacheKey, cacheEntry{
				statusCode:  resp.StatusCode,
				contentType: ct,
				body:        bytes.Clone(body),
			})
		}
		latMs := float64(time.Since(t0).Microseconds()) / 1000.0
		w.Header().Set("Content-Type", ct)
		w.Header().Set("X-Cache", "MISS")
		w.Header().Set("X-Cache-Latency-Ms", fmt.Sprintf("%.3f", latMs))
		w.WriteHeader(resp.StatusCode)
		_, _ = w.Write(body)
		return
	}

	// Non-cached endpoints (POST /api/predict-segment, SSE /api/run-pipeline/stream)
	if strings.Contains(r.URL.Path, "stream") {
		w.Header().Set("X-Accel-Buffering", "no")
	}
	g.proxy.ServeHTTP(w, r)
}

func (g *gatewayServer) routes() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("/health", g.handleHealth)
	mux.HandleFunc("/api/", g.handleAPI)

	sub, err := fs.Sub(embeddedWeb, "web")
	if err != nil {
		log.Fatalf("embedded web error: %v", err)
	}
	mux.Handle("/", http.FileServer(http.FS(sub)))
	return mux
}

func main() {
	port := envStr("GATEWAY_PORT", "8080")
	engineURL := envStr("ANALYTICS_ENGINE_URL", "http://analytics-engine:8000")
	ttlSec := envInt("CACHE_TTL_SECONDS", 300)
	rps := float64(envInt("RATE_LIMIT_RPS", 30))
	burst := float64(envInt("RATE_LIMIT_BURST", 60))

	srv, err := newGatewayServer(engineURL, time.Duration(ttlSec)*time.Second, rps, burst)
	if err != nil {
		log.Fatalf("invalid ANALYTICS_ENGINE_URL: %v", err)
	}

	log.Printf("Go Gateway listening on :%s -> %s (TTL=%ds)", port, engineURL, ttlSec)
	if err := http.ListenAndServe(":"+port, srv.routes()); err != nil {
		log.Fatal(err)
	}
}
