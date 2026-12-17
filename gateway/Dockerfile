FROM golang:1.24-alpine AS builder

WORKDIR /src
COPY go.mod .
COPY main.go main_test.go ./
COPY web/ ./web/

RUN CGO_ENABLED=0 GOOS=linux go build -ldflags="-s -w" -o /gateway .

FROM alpine:3.21

RUN apk add --no-cache ca-certificates wget \
    && adduser -D -H -u 10001 appuser

COPY --from=builder /gateway /usr/local/bin/gateway
USER appuser

EXPOSE 8080

HEALTHCHECK --interval=20s --timeout=3s --start-period=5s --retries=3 \
    CMD wget -qO- http://localhost:8080/health >/dev/null || exit 1

ENTRYPOINT ["/usr/local/bin/gateway"]
