package main

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

func TestHealthEndpoint(t *testing.T) {
	mockEngine := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"status":"ok","service":"analytics-engine","rss_mib":120.5}`))
	}))
	defer mockEngine.Close()

	gw, err := newGatewayServer(mockEngine.URL, 60*time.Second, 50, 50)
	if err != nil {
		t.Fatal(err)
	}

	req := httptest.NewRequest(http.MethodGet, "/health", nil)
	rec := httptest.NewRecorder()
	gw.routes().ServeHTTP(rec, req)

	if rec.Code != http.StatusOK {
		t.Fatalf("expected 200, got %d", rec.Code)
	}
	var payload map[string]any
	if err := json.Unmarshal(rec.Body.Bytes(), &payload); err != nil {
		t.Fatal(err)
	}
	if payload["status"] != "ok" || payload["service"] != "go-api-gateway" {
		t.Fatalf("unexpected health payload: %v", payload)
	}
}

func TestTTLCacheMissThenHit(t *testing.T) {
	var upstreamHits atomic.Int32
	mockEngine := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		upstreamHits.Add(1)
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"hopkins":{"hopkins_mean":0.89}}`))
	}))
	defer mockEngine.Close()

	gw, _ := newGatewayServer(mockEngine.URL, 60*time.Second, 50, 50)
	handler := gw.routes()

	req1 := httptest.NewRequest(http.MethodGet, "/api/summary", nil)
	rec1 := httptest.NewRecorder()
	handler.ServeHTTP(rec1, req1)
	if rec1.Header().Get("X-Cache") != "MISS" {
		t.Fatalf("expected MISS on first request, got %s", rec1.Header().Get("X-Cache"))
	}

	req2 := httptest.NewRequest(http.MethodGet, "/api/summary", nil)
	rec2 := httptest.NewRecorder()
	handler.ServeHTTP(rec2, req2)
	if rec2.Header().Get("X-Cache") != "HIT" {
		t.Fatalf("expected HIT on second request, got %s", rec2.Header().Get("X-Cache"))
	}
	if upstreamHits.Load() != 1 {
		t.Fatalf("expected upstream called once, got %d", upstreamHits.Load())
	}
}

func TestRateLimiterBlocksBurst(t *testing.T) {
	mockEngine := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		_, _ = w.Write([]byte(`{}`))
	}))
	defer mockEngine.Close()

	gw, _ := newGatewayServer(mockEngine.URL, 60*time.Second, 1, 2)
	handler := gw.routes()

	for i := 0; i < 2; i++ {
		req := httptest.NewRequest(http.MethodGet, "/api/summary", nil)
		req.RemoteAddr = "10.0.0.5:1234"
		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, req)
		if rec.Code != http.StatusOK {
			t.Fatalf("request %d expected 200, got %d", i, rec.Code)
		}
	}

	req3 := httptest.NewRequest(http.MethodGet, "/api/summary", nil)
	req3.RemoteAddr = "10.0.0.5:1234"
	rec3 := httptest.NewRecorder()
	handler.ServeHTTP(rec3, req3)
	if rec3.Code != http.StatusTooManyRequests {
		t.Fatalf("expected 429 on burst exceed, got %d", rec3.Code)
	}
}

func TestEmbeddedFrontendServed(t *testing.T) {
	gw, _ := newGatewayServer("http://localhost:8000", 60*time.Second, 50, 50)
	req := httptest.NewRequest(http.MethodGet, "/", nil)
	rec := httptest.NewRecorder()
	gw.routes().ServeHTTP(rec, req)

	if rec.Code != http.StatusOK {
		t.Fatalf("expected 200 serving embedded index.html, got %d", rec.Code)
	}
	if !strings.Contains(rec.Body.String(), "Big Data") {
		t.Fatalf("expected dashboard HTML title")
	}
}

func TestStreamingCSVValidator(t *testing.T) {
	gw, _ := newGatewayServer("http://localhost:8000", 60*time.Second, 50, 50)
	csvBody := "Invoice,StockCode,Quantity,Price,Customer ID\n489434,85048,12,6.95,13085\n489435,79323P,12,6.75,13085\n"
	req := httptest.NewRequest(http.MethodPost, "/api/validate-csv", strings.NewReader(csvBody))
	rec := httptest.NewRecorder()
	gw.routes().ServeHTTP(rec, req)

	if rec.Code != http.StatusOK {
		t.Fatalf("expected 200, got %d", rec.Code)
	}
	var res map[string]any
	if err := json.Unmarshal(rec.Body.Bytes(), &res); err != nil {
		t.Fatal(err)
	}
	if res["rows_streamed"] != float64(2) || res["column_count"] != float64(5) {
		t.Fatalf("unexpected CSV validation result: %v", res)
	}
}
